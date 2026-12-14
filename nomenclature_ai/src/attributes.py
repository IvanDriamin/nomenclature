import re

PIPE_TYPES = {
    "бесшовная": [r"бесшовн", r"\bбш\b"],
    "электросварная": [r"электросварн", r"\bэсв\b"],
    "обсадная": [r"обсадн", r"оттг", r"оттм"],
    "нкт": [r"\bнкт\b"],
    "бурильная": [r"бурильн", r"убт", r"вбт"],
}


def extract_attributes(text: str) -> dict:
    s = str(text or "").lower().replace("×", "x").replace("х", "x")
    result = {
        "Тип трубы": None,
        "Диаметр": None,
        "Толщина стенки": None,
        "Марка стали": None,
        "Стандарт/ТУ": [],
        "Покрытие": [],
        "Условия эксплуатации": [],
    }
    for label, patterns in PIPE_TYPES.items():
        if any(re.search(p, s, re.I) for p in patterns):
            result["Тип трубы"] = label
            break
    dims = re.search(
        r"(?<!\d)(\d{2,4}(?:[.,]\d+)?)\s*x\s*(\d{1,2}(?:[.,]\d+)?)(?!\d)", s
    )
    if dims:
        result["Диаметр"] = dims.group(1).replace(",", ".")
        result["Толщина стенки"] = dims.group(2).replace(",", ".")
    steel = re.search(
        r"\b(?:к\s?\d{2}|\d{2}г\d(?:с|ф)?|ст\.?\s?\d{1,2}\w*|\d{4}[a-z]{1,3})\b",
        s,
        re.I,
    )
    if steel:
        result["Марка стали"] = re.sub(r"\s+", "", steel.group(0)).upper()
    result["Стандарт/ТУ"] = list(
        dict.fromkeys(
            re.findall(r"\b(?:гост|ту|api)\s*(?:р\s*)?(?:spec\s*)?[\w./-]+", s, re.I)
        )
    )
    for term in [
        "наружным покрытием",
        "внутренним покрытием",
        "трехслойным",
        "полимерным",
        "эпоксидным",
        "цинковым",
        "стандарт-80",
    ]:
        if term in s:
            result["Покрытие"].append(term)
    for term in [
        "коррозион",
        "хладостой",
        "повышенной температур",
        "сероводород",
        "агрессивн",
        "усиленного типа",
    ]:
        if term in s:
            result["Условия эксплуатации"].append(term)
    return result


def compare_attributes(query: str, candidate: str) -> list[str]:
    a, b = extract_attributes(query), extract_attributes(candidate)
    warnings = []
    critical = ["Тип трубы", "Диаметр", "Толщина стенки", "Марка стали"]
    for field in critical:
        av, bv = a[field], b[field]
        if av and bv and av != bv:
            warnings.append(f"Различие: {field.lower()} - запрос: {av}, кандидат: {bv}")
        elif av and not bv:
            warnings.append(f"Не удалось проверить поле '{field.lower()}' у кандидата")
    if (
        a["Стандарт/ТУ"]
        and b["Стандарт/ТУ"]
        and set(a["Стандарт/ТУ"]) != set(b["Стандарт/ТУ"])
    ):
        warnings.append("Стандарты/ТУ различаются, требуется проверка специалиста")
    elif a["Стандарт/ТУ"] and not b["Стандарт/ТУ"]:
        warnings.append("Стандарт/ТУ кандидата не определён.")
    if a["Покрытие"] and not b["Покрытие"]:
        warnings.append("Покрытие в кандидате не подтверждено текстовыми признаками")
    if a["Условия эксплуатации"] and not b["Условия эксплуатации"]:
        warnings.append("Условия эксплуатации в кандидате не определены")
    return warnings
