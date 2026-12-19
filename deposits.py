"""Режим «Вклад» — учебная задача урока.

Пользователь «открывает вклад» в какой-то валюте, а программа при каждом
обновлении курсов запоминает, сколько вклад стоит в рублях, и показывает
прибыль/убыток с момента открытия.
"""

import json
import os
from datetime import datetime

from converter import convert_amount

DEPOSITS_PATH = "deposits.json"
DEPOSIT_JOURNAL = "deposits_history.jsonl"
TARGET = "RUB"  # вклады отслеживаем в отношении к рублю


def open_deposit(currency: str, amount: float, rates: dict,
                 deposits_path: str = DEPOSITS_PATH) -> dict:
    """Открыть вклад: запомнить валюту, сумму и рубль-оценку на момент входа."""
    deposit = {
        "currency": currency,
        "amount": amount,
        "opened_at": datetime.now().isoformat(timespec="seconds"),
        "opened_value_rub": convert_amount(rates, currency, TARGET, amount),
    }
    try:
        deposits = load_deposits(deposits_path)
    except (OSError, json.JSONDecodeError):
        deposits = []
    deposits.append(deposit)
    with open(deposits_path, "w", encoding="utf-8") as file:
        json.dump(deposits, file, ensure_ascii=False, indent=4)
    return deposit


def load_deposits(deposits_path: str = DEPOSITS_PATH) -> list:
    """Прочитать список вкладов; если файла нет — пустой список."""
    if not os.path.exists(deposits_path):
        return []
    with open(deposits_path, "r", encoding="utf-8") as file:
        return json.load(file)


def current_value_rub(deposit: dict, rates: dict) -> float:
    """Сколько вклад стоит в рублях по текущим курсам."""
    return convert_amount(rates, deposit["currency"], TARGET,
                          deposit["amount"])


def record_values(deposits: list, rates: dict,
                  journal_path: str = DEPOSIT_JOURNAL):
    """Записать рублёвую стоимость вкладов в историю (при свежем курсе)."""
    if not deposits:
        return
    row = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "values": {dep["currency"]: round(current_value_rub(dep, rates), 2)
                   for dep in deposits},
    }
    try:
        with open(journal_path, "a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def deposit_rows(deposits: list, rates: dict) -> list:
    """Строки для таблицы вкладов: сумма, рублёвая оценка, изменение."""
    rows = []
    for dep in deposits:
        value = current_value_rub(dep, rates)
        opened = dep.get("opened_value_rub", value)
        change = value - opened
        rows.append({
            "currency": dep["currency"],
            "amount": dep["amount"],
            "opened_at": dep["opened_at"],
            "opened_value_rub": opened,
            "value_rub": value,
            "change_rub": change,
        })
    return rows
