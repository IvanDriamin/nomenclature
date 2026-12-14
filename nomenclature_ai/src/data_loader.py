from pathlib import Path
import pandas as pd
from .config import REQUIRED_COLUMNS

COLUMN_ALIASES = {
    "Полное наименование МТР": "Номенклатура заказчика",
    "Номенклатура заказчика": "Номенклатура заказчика",
    "Замены": "Замена",
    "Замена": "Замена",
}


def read_training_file(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        book = pd.ExcelFile(path)
        frames = []
        for sheet in book.sheet_names:
            if sheet.strip().lower() in {"расчет нмц", "расчет нмц "}:
                continue
            try:
                df = pd.read_excel(path, sheet_name=sheet)
            except Exception:
                continue
            if df.shape[1] < 2:
                continue
            renamed = {c: COLUMN_ALIASES.get(str(c).strip()) for c in df.columns}
            df = df.rename(columns=renamed)
            if {"Номенклатура заказчика", "Замена"}.issubset(df.columns):
                part = df[["Номенклатура заказчика", "Замена"]].copy()
                part["Источник-лист"] = sheet
                frames.append(part)
        if not frames:
            raise ValueError(
                "Не найдены листы с обязательными колонками номенклатуры и замены"
            )
        data = pd.concat(frames, ignore_index=True)
    elif suffix == ".csv":
        data = pd.read_csv(path, encoding="utf-8-sig")
        data = data.rename(
            columns={c: COLUMN_ALIASES.get(str(c).strip()) for c in data.columns}
        )
        if not {"Номенклатура заказчика", "Замена"}.issubset(data.columns):
            raise ValueError(
                "CSV должен содержать колонки 'Номенклатура заказчика' и 'Замена'"
            )
        data = data[["Номенклатура заказчика", "Замена"]].copy()
    else:
        raise ValueError("Поддерживаются только XLSX, XLS и CSV")

    data["Номенклатура заказчика"] = (
        data["Номенклатура заказчика"].fillna("").astype(str).str.strip()
    )
    data["Замена"] = data["Замена"].fillna("").astype(str).str.strip()
    data = data[(data["Номенклатура заказчика"] != "") & (data["Замена"] != "")]
    data = data.drop_duplicates(
        subset=["Номенклатура заказчика", "Замена"]
    ).reset_index(drop=True)
    if data.empty:
        raise ValueError("После удаления пустых строк не осталось обучающих примеров")
    return data


def data_quality_report(df: pd.DataFrame) -> dict:
    q, r = "Номенклатура заказчика", "Замена"
    return {
        "rows": int(len(df)),
        "unique_queries": int(df[q].nunique()),
        "unique_replacements": int(df[r].nunique()),
        "missing_queries": int(df[q].isna().sum()),
        "missing_replacements": int(df[r].isna().sum()),
        "duplicate_pairs": int(df.duplicated([q, r]).sum()),
    }
