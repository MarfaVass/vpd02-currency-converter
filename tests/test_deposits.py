"""Тесты режима «Вклад» (deposits.py) на подставных курсах."""

import pytest

import deposits as deposits_module
from deposits import deposit_rows, open_deposit, record_values

RATES = {"RUB": 83.271046, "EUR": 0.935268, "GBP": 0.782579, "USD": 1}


def test_open_deposit_records_rub_value(tmp_path):
    """При открытии фиксируется рублёвая стоимость на момент входа."""
    path = tmp_path / "deposits.json"
    deposit = open_deposit("EUR", 100, RATES, deposits_path=str(path))
    expected = 100 * RATES["RUB"] / RATES["EUR"]
    assert deposit["opened_value_rub"] == pytest.approx(expected)


def test_open_deposit_appends(tmp_path):
    """Второй вклад не затирает первый."""
    path = tmp_path / "deposits.json"
    open_deposit("EUR", 100, RATES, deposits_path=str(path))
    open_deposit("GBP", 50, RATES, deposits_path=str(path))
    stored = deposits_module.load_deposits(str(path))
    assert [d["currency"] for d in stored] == ["EUR", "GBP"]


def test_deposit_rows_profit(tmp_path):
    """Рост курса даёт положительное изменение, падение — отрицательное."""
    path = tmp_path / "deposits.json"
    open_deposit("EUR", 1000, RATES, deposits_path=str(path))
    stored = deposits_module.load_deposits(str(path))
    up = deposit_rows(stored, {"EUR": 0.008, "RUB": 1})[0]  # 1 EUR = 125 RUB — вырос
    down = deposit_rows(stored, {"EUR": 0.5, "RUB": 1})[0]  # 1 EUR = 2 RUB — упал
    assert up["change_rub"] > 0
    assert down["change_rub"] < 0


def test_record_values_writes_jsonl(tmp_path):
    """История стоимости вкладов дописывается в журнал."""
    path = tmp_path / "deposit_history.jsonl"
    record_values([{"currency": "EUR", "amount": 10}], RATES,
                  journal_path=str(path))
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert "EUR" in lines[0]
    # второй вызов должен дописать, а не перезаписать
    record_values([{"currency": "EUR", "amount": 10}], RATES,
                  journal_path=str(path))
    assert len(path.read_text(encoding="utf-8").strip().splitlines()) == 2
