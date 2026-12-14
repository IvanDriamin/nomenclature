import re
import unicodedata


def normalize_text(value) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().replace("ё", "е")
    text = text.replace("×", "х").replace("х", "x")
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([xх])\s*", r"\1", text)
    text = re.sub(r"\s*([-/,])\s*", r"\1", text)
    return text.strip()


def split_replacements(value) -> list[str]:
    if value is None:
        return []
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return []
    parts = re.split(r"\s+или\s+", text, flags=re.IGNORECASE)
    cleaned = []
    for part in parts:
        part = re.sub(r"^\s*или\s*|\s*или\s*$", "", part, flags=re.I).strip(" ;,\n\t")
        if part and part not in cleaned:
            cleaned.append(part)
    return cleaned
