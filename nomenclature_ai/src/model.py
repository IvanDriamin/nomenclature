from collections import defaultdict
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion
from .text_utils import normalize_text, split_replacements
from .attributes import extract_attributes, compare_attributes
from .config import MODEL_PATH, MODEL_DIR, TOP_K


class NomenclatureSearch:
    def __init__(self):
        self.vectorizer = FeatureUnion(
            [
                (
                    "char",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(2, 5),
                        min_df=1,
                        max_features=250000,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "word",
                    TfidfVectorizer(
                        analyzer="word",
                        token_pattern=r"(?u)\b\w+\b",
                        ngram_range=(1, 2),
                        min_df=1,
                        max_features=100000,
                        sublinear_tf=True,
                    ),
                ),
            ],
            transformer_weights={"char": 0.75, "word": 0.25},
        )
        self.candidates = []
        self.matrix = None
        self.examples = defaultdict(list)
        self.training_rows = []

    def fit(self, df):
        candidate_sources = defaultdict(list)
        self.training_rows = []
        for _, row in df.iterrows():
            query = str(row["Номенклатура заказчика"]).strip()
            raw_repl = str(row["Замена"]).strip()
            self.training_rows.append({"query": query, "replacement_raw": raw_repl})
            for replacement in split_replacements(raw_repl):
                key = normalize_text(replacement)
                if not key:
                    continue
                candidate_sources[key].append((replacement, query))
                self.examples[key].append(query)
        self.candidates = []
        docs = []
        for key, pairs in candidate_sources.items():
            display = pairs[0][0]
            linked_queries = list(dict.fromkeys(q for _, q in pairs))
            doc = display + " " + " ".join(linked_queries[:30])
            self.candidates.append(
                {"key": key, "replacement": display, "source_queries": linked_queries}
            )
            docs.append(normalize_text(doc))
        if not docs:
            raise ValueError("В датасете не обнаружены варианты замен")
        self.matrix = self.vectorizer.fit_transform(docs)
        return self

    def search(self, query: str, top_k: int = TOP_K):
        query = str(query or "").strip()
        if not query:
            raise ValueError("Введите наименование позиции заказчика")
        if self.matrix is None:
            raise RuntimeError("Модель не обучена, начала выполните обучение")
        qvec = self.vectorizer.transform([normalize_text(query)])
        scores = cosine_similarity(qvec, self.matrix).ravel()
        qattrs = extract_attributes(query)
        results = []
        for idx, score in enumerate(scores):
            cand = self.candidates[idx]
            replacement = cand["replacement"]
            attrs = extract_attributes(replacement)
            adjusted = float(score)
            notes = []
            if qattrs["Тип трубы"] == "электросварная" and qattrs["Диаметр"]:
                try:
                    diameter = float(qattrs["Диаметр"].replace(",", "."))
                except ValueError:
                    diameter = None
                if (
                    diameter is not None
                    and diameter <= 530
                    and attrs["Тип трубы"] == "бесшовная"
                ):
                    adjusted += 0.025
                    notes.append(
                        "Бизнес-правило: бесшовная труба предложена как кандидат для электросварной при диаметре ≤ 530 мм, требуется экспертная проверка"
                    )
            warnings = compare_attributes(query, replacement)
            results.append(
                {
                    "replacement": replacement,
                    "score": float(score),
                    "adjusted_score": adjusted,
                    "warnings": warnings,
                    "business_notes": notes,
                    "source_queries": cand["source_queries"][:3],
                    "attributes": attrs,
                }
            )
        results.sort(key=lambda x: x["adjusted_score"], reverse=True)
        return results[: max(1, int(top_k))]

    def save(self, path=MODEL_PATH):
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path, compress=3)

    @staticmethod
    def load(path=MODEL_PATH):
        return joblib.load(path)
