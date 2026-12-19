"""Тесты чистых функций конвертации (converter.py)."""

import pytest

from converter import convert_amount, get_rates_map, unsupported_codes

RATES = {"RUB": 83.271046, "EUR": 0.935268, "GBP": 0.782579, "USD": 1}


def test_rates_map_from_rates_field():
    """Open Access кладёт курсы в rates."""
    data = {"rates": RATES}
    assert get_rates_map(data) == RATES


def test_rates_map_from_conversion_rates_field():
    """Стандартный эндпоинт (по документации) кладёт курсы в conversion_rates."""
    data = {"conversion_rates": RATES}
    assert get_rates_map(data) == RATES


def test_rates_map_empty_data():
    """Без курсов возвращается пустой словарь, а не исключение."""
    assert get_rates_map({}) == {}


def test_convert_amount_eur_to_gbp():
    """Критерий приёмки: USD→RUB и EUR→GBP считаются одинаково от кэша и от свежего."""
    result = convert_amount(RATES, "EUR", "GBP", 5)
    assert result == pytest.approx(4.1837, abs=1e-3)


def test_convert_amount_any_base():
    """Пересчёт пары не зависит от базовой валюты кэша."""
    by_usd = convert_amount(RATES, "EUR", "GBP", 1000)
    by_rub = convert_amount({"RUB": 1,
                             "EUR": RATES["EUR"] / RATES["RUB"],
                             "GBP": RATES["GBP"] / RATES["RUB"]},
                            "EUR", "GBP", 1000)
    assert by_usd == pytest.approx(by_rub, rel=1e-6)


def test_unsupported_codes():
    """Невалидные коды находятся, валидные не трогаются."""
    assert unsupported_codes(RATES, "SSS", "GBP") == ["SSS"]
    assert unsupported_codes(RATES, "EUR") == []
