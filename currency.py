"""Конвертер валют на основе Exchange Rate API (урок VPd02).

Базовый уровень ДЗ: получение курсов, кэш в JSON на 24 часа, мини-CLI.
Open Access endpoint бесплатный и работает без API-ключа.
"""

import json
import os
import time

import requests

# Валюты, курсы которых показываем для любой базовой валюты
FAVORITE_CURRENCIES = ["RUB", "EUR", "GBP"]

# Файл кэша лежит рядом со скриптом
CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "currency_rate.json")

# Срок жизни кэша: 24 часа (сервис сам обновляет курсы раз в сутки)
CACHE_TTL = 24 * 60 * 60


def get_currency_rates(base: str) -> dict:
    """Получить актуальный ответ API для базовой валюты.

    base — код базовой валюты, например "USD".
    Возвращает словарь с ответом API или пустой словарь, если запрос не удался.
    Все ошибки объясняются пользователю словами, без стектрейса.
    """
    url = f"https://open.er-api.com/v6/latest/{base}"
    try:
        response = requests.get(url, timeout=10)
    except requests.RequestException as error:
        print(f"Ошибка сети: не удалось связаться с сервисом ({error}).")
        print("Проверь подключение к интернету и попробуй ещё раз.")
        return {}

    if response.status_code != 200:
        print(f"Ошибка: сервер вернул код {response.status_code}.")
        return {}

    data = response.json()
    if data.get("result") == "error":
        print(f"Ошибка API ({data.get('error-type', 'неизвестная')}): "
              f"запрос с такой базовой валютой обрабатывать нельзя.")
        return {}

    return data


def save_to_file(data: dict, path: str = CACHE_PATH):
    """Сохранить ответ API в JSON-файл (кэш)."""
    try:
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
        print(f"Данные сохранены в {os.path.basename(path)}")
    except OSError as error:
        print(f"Не удалось сохранить файл: {error}")


def read_from_file(path: str = CACHE_PATH) -> dict:
    """Прочитать кэш из JSON-файла."""
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Не удалось прочитать файл кэша: {error}")
        return {}


def is_cache_fresh(path: str = CACHE_PATH,
                   max_age: int = CACHE_TTL) -> bool:
    """Свеж ли кэш: файл существует и моложе max_age секунд (24 ч)."""
    if not os.path.exists(path):
        return False
    file_age = time.time() - os.path.getmtime(path)
    return file_age < max_age


def show_rates(data: dict, base: str):
    """Вывести курсы избранных валют относительно базовой."""
    rates = data.get("rates") or data.get("conversion_rates") or {}
    print(f"\nКурсы относительно {base} "
          f"(обновлено: {data.get('time_last_update_utc')}):")
    for currency in FAVORITE_CURRENCIES:
        rate = rates.get(currency)
        if rate is None:
            print(f"  {currency}: нет в списке поддерживаемых валют")
        else:
            print(f"  1 {base} = {rate} {currency}")


def main():
    """Мини-CLI: ввод базовой валюты и вывод курсов."""
    print("=== Конвертер валют (Exchange Rate API) ===")
    base = input("Введи базовую валюту (например, USD): ").strip().upper()
    if not base:
        print("Код валюты не введён.")
        return

    if is_cache_fresh():
        data = read_from_file()
        base_code = data.get("base_code", "")
        if base_code == base:
            print(f"Беру курсы из кэша ({CACHE_TTL // 3600} ч ещё не прошли).")
        else:
            # В кэше другая базовая валюта — обновляем данные
            data = get_currency_rates(base)
            if data:
                save_to_file(data)
    else:
        print("Кэша нет или ему больше суток — обновляю с API.")
        data = get_currency_rates(base)
        if data:
            save_to_file(data)

    if data:
        show_rates(data, base)


if __name__ == "__main__":
    main()
