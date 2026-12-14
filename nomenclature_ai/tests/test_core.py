from src.text_utils import normalize_text, split_replacements
from src.attributes import extract_attributes, compare_attributes


def test_normalization_preserves_identifiers():
    s=normalize_text('Труба 219 × 8 ГОСТ 10704-91')
    assert '219x8' in s and '10704-91' in s


def test_split_explicit_alternatives_only():
    assert split_replacements('Труба А или Труба Б') == ['Труба А','Труба Б']
    assert len(split_replacements('ГОСТ 10704-91, ГОСТ 10705-80')) == 1


def test_attribute_extraction():
    a=extract_attributes('Труба электросварная 219х8 К52 ГОСТ 10704-91')
    assert a['Тип трубы']=='электросварная'
    assert a['Диаметр']=='219'
    assert a['Толщина стенки']=='8'
    assert a['Марка стали']=='К52'


def test_critical_difference_warning():
    warnings=compare_attributes('Труба 219х8', 'Труба 273х10')
    assert any('диаметр' in x for x in warnings)
