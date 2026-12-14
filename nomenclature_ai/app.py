import sys, time
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.config import MODEL_PATH, DATA_DIR
from src.model import NomenclatureSearch
from src.data_loader import read_training_file, data_quality_report
from src.train import load_many

st.set_page_config(page_title="Поиск номенклатуры", layout="wide")
st.title("Система поиска номенклатуры")
st.caption(
    "Локальный рекомендательный поиск, результаты не подтверждают техническую эквивалентность изделий"
)


@st.cache_resource
def get_model(path, mtime):
    return NomenclatureSearch.load(path)


with st.sidebar:
    st.header("Модель")
    if MODEL_PATH.exists():
        st.success("Обученная модель найдена")
    else:
        st.warning("Модель ещё не обучена")
    st.markdown(
        "Для переобучения запустите `python -m src.train` после размещения файлов в `data/`"
    )

query = st.text_area(
    "Наименование позиции заказчика",
    height=110,
    placeholder="Например: Труба электросварная 219х8 ГОСТ ...",
)
if st.button("Найти 5 подходящих замен", type="primary", use_container_width=True):
    if not query.strip():
        st.error("Введите наименование позиции заказчика")
    elif not MODEL_PATH.exists():
        st.error("Модель не найдена, сначала выполните обучение по инструкции")
    else:
        try:
            model = get_model(str(MODEL_PATH), MODEL_PATH.stat().st_mtime)
            start = time.perf_counter()
            results = model.search(query, 5)
            elapsed = time.perf_counter() - start
            st.caption(f"Время поиска: {elapsed:.3f} сек.")
            if not results:
                st.warning("Подходящие кандидаты не найдены")
            for i, item in enumerate(results, 1):
                with st.container(border=True):
                    c1, c2 = st.columns([8, 1])
                    c1.markdown(f"**{i}. {item['replacement']}**")
                    c2.metric("Сходство", f"{item['score']*100:.1f}%")
                    if item["source_queries"]:
                        st.caption(
                            "Исходные примеры заказчика: "
                            + " | ".join(item["source_queries"])
                        )
                    if item["business_notes"]:
                        for note in item["business_notes"]:
                            st.info(note)
                    if item["warnings"]:
                        for warning in item["warnings"]:
                            st.warning(warning)
                    else:
                        st.caption(
                            "Автоматически обнаруженных различий по извлечённым полям нет, не является подтверждением эквивалентности"
                        )
                    with st.expander("Извлечённые атрибуты"):
                        st.json(item["attributes"])
            st.download_button(
                "Скачать результаты TXT",
                "\n\n".join(
                    [
                        f"{i}. {r['replacement']}\nСходство: {r['score']:.4f}\nПредупреждения: {'; '.join(r['warnings'])}"
                        for i, r in enumerate(results, 1)
                    ]
                ),
                file_name="search_results.txt",
            )
        except Exception as e:
            st.error(f"Ошибка поиска: {e}")

st.divider()
st.subheader("Проверка и переобучение данных")
uploads = st.file_uploader(
    "Загрузить новые XLSX/CSV для проверки (не запускает обучение автоматически)",
    type=["xlsx", "csv"],
    accept_multiple_files=True,
)
if uploads:
    import tempfile

    paths = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for up in uploads:
                p = Path(tmp) / up.name
                p.write_bytes(up.getvalue())
                paths.append(p)
            df = load_many(paths)
            st.json(data_quality_report(df))
            st.dataframe(df.head(20), use_container_width=True)
            st.info(
                "Для обновления модели сохраните файл(ы) в папку data и выполните команду обучения из README"
            )
    except Exception as e:
        st.error(f"Не удалось прочитать файлы: {e}")
