"""Чистые функции работы с курсами (без сети и диска).

Их удобно покрывать тестами: на вход словари, на выход словари/числа.
"""


def get_rates_map(data: dict) -> dict:
    """Достать словарь курсов из ответа API.

    Стандартный эндпоинт (по документации) кладёт курсы в conversion_rates,
    а Open Access (open.er-api.com) отдаёт их в rates — проверяем оба.
    """
    return data.get("rates") or data.get("conversion_rates") or {}


def convert_amount(rates: dict, currency_from: str, currency_to: str,
                   amount: float) -> float:
    """Конвертировать сумму: курс пары = rates[to] / rates[from].

    Работает при любой базовой валюте кэша, потому что rates содержит
    курсы ко всем поддерживаемым валютам.
    """
    rate = rates[currency_to] / rates[currency_from]
    return amount * rate


def unsupported_codes(rates: dict, *codes: str) -> list:
    """Вернуть коды, которых нет в списке поддерживаемых валют."""
    return [code for code in codes if code not in rates]
