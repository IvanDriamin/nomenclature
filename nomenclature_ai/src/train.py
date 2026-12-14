import argparse, json, shutil
from pathlib import Path
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from .config import DATA_DIR, MODEL_PATH
from .data_loader import read_training_file, data_quality_report
from .model import NomenclatureSearch
from .text_utils import normalize_text, split_replacements


def load_many(paths):
    parts = []
    for p in paths:
        df = read_training_file(p)
        df["Файл-источник"] = Path(p).name
        parts.append(df)
    return (
        pd.concat(parts, ignore_index=True)
        .drop_duplicates(["Номенклатура заказчика", "Замена"])
        .reset_index(drop=True)
    )


def evaluate(df, test_size=0.2):
    groups = df["Номенклатура заказчика"].map(normalize_text)
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=42)
    train_idx, test_idx = next(splitter.split(df, groups=groups))
    train, test = df.iloc[train_idx], df.iloc[test_idx]
    model = NomenclatureSearch().fit(train)
    hit1 = hit5 = eligible = 0
    for _, row in test.iterrows():
        expected = {normalize_text(x) for x in split_replacements(row["Замена"])}
        if not expected:
            continue
        if not expected.intersection({c["key"] for c in model.candidates}):
            continue
        eligible += 1
        ranked = model.search(row["Номенклатура заказчика"], 5)
        found = [normalize_text(x["replacement"]) for x in ranked]
        hit1 += int(bool(found and found[0] in expected))
        hit5 += int(any(x in expected for x in found))
    return {
        "train_rows": len(train),
        "test_rows": len(test),
        "evaluable_test_rows": eligible,
        "top1_accuracy": round(hit1 / eligible, 4) if eligible else None,
        "recall_at_5": round(hit5 / eligible, 4) if eligible else None,
        "note": "Оценка только по тестовым парам, целевая замена в train, не является независимым подтверждением технической эквивалентности",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "files",
        nargs="*",
        help="Пути к XLSX/CSV; если не заданы, используются все XLSX в data/",
    )
    parser.add_argument("--no-eval", action="store_true")
    args = parser.parse_args()
    files = args.files or [str(p) for p in DATA_DIR.glob("*.xlsx")]
    if not files:
        raise SystemExit("Нет входных файлов, поместите XLSX в data/ или укажите пути")
    df = load_many(files)
    report = {
        "quality": data_quality_report(df),
        "files": [Path(p).name for p in files],
    }
    if not args.no_eval:
        report["evaluation"] = evaluate(df)
    model = NomenclatureSearch().fit(df)
    model.save()
    with open(DATA_DIR / "training_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nМодель сохранена: {MODEL_PATH}")


if __name__ == "__main__":
    main()
