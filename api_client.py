"""HTTP-клиент Exchange Rate API (урок VPd02, средний уровень).

Отдельный модуль для запросов к API: только сеть, никакого ввода-вывода на диск.
"""

import requests

BASE_URL = "https://open.er-api.com/v6/latest/"


class ApiError(Exception):
    """Ошибка обращения к API (сеть, статус, отказ сервиса)."""


def get_currency_rates(base: str) -> dict:
    """Получить ответ API для базовой валюты base.

    Возвращает словарь с полным ответом API.
    Бросает ApiError с человеко-читаемым текстом, а не стектрейс.
    """
    url = f"{BASE_URL}{base}"  # например: https://open.er-api.com/v6/latest/USD
    try:
        response = requests.get(url, timeout=10)
    except requests.RequestException as error:
        raise ApiError(
            f"Ошибка сети: не удалось связаться с сервисом ({error})."
        ) from error

    if response.status_code != 200:
        raise ApiError(f"Ошибка: сервер вернул код {response.status_code}.")

    data = response.json()
    if data.get("result") == "error":
        raise ApiError(
            f"Ошибка API ({data.get('error-type', 'неизвестная')}): "
            f"запрос обрабатывать нельзя."
        )
    return data
