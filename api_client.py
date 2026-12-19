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


def get_history(currency_from: str, currency_to: str,
                days: int = 30, start: str = None, end: str = None) -> dict:
    """Получить дневную историю курса (frankfurter.app, курсы ЕЦБ).

    Либо за последние days дней, либо по явному диапазону дат ISO
    'YYYY-MM-DD' (start, end). Возвращает словарь {дата: {код: курс}}.
    """
    from datetime import date, timedelta  # локальный импорт: только здесь нужен

    # несколько валют сразу: ?to=EUR,GBP,JPY — ЕЦБ это поддерживает
    targets = (",".join(currency_to)
               if isinstance(currency_to, (list, tuple)) else currency_to)

    if start:
        span = f"{start}..{end}" if end else f"{start}.."
    else:
        span = f"{date.today() - timedelta(days=days)}.."
    url = f"https://api.frankfurter.app/{span}?from={currency_from}&to={targets}"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
    except requests.RequestException as error:
        if error.response is not None and error.response.status_code == 404 \
                or "RUB" in (currency_from, currency_to):
            # ЕЦБ перестал публиковать курс рубля в 2022 г. — пара в 404
            raise ApiError(
                f"История для пары {currency_from}/{currency_to} недоступна: "
                f"сервис ЕЦБ не публикует курс RUB с 2022 года. "
                f"Возьми другую пару, например EUR/GBP, USD/EUR или GBP/USD."
            ) from error
        raise ApiError(
            f"Ошибка сети при запросе истории: не удалось связаться "
            f"с сервисом ({error})."
        ) from error
    data = response.json()
    rates_by_date = data.get("rates", {})
    if not rates_by_date:
        raise ApiError(
            f"История для пары {currency_from}/{currency_to} недоступна "
            f"(сервис ЕЦБ не публикует некоторые курсы, например RUB с 2022 г.)."
        )
    return rates_by_date
