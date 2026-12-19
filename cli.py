"""Интерфейс конвертера валют (урок VPd02, средний уровень).

Меню: курсы избранных валют и конвертер суммы с валидацией кодов валют.
"""

from api_client import ApiError, get_currency_rates
from storage import (CACHE_TTL, DEFAULT_PATH, StorageError, is_cache_fresh,
                     read_from_file, save_to_file)

FAVORITE_CURRENCIES = ["RUB", "EUR", "GBP"]


def get_rates(base: str) -> dict:
    """Вернуть данные для base: из кэша, если он свеж, иначе с API."""
    if is_cache_fresh(DEFAULT_PATH):
        try:
            data = read_from_file(DEFAULT_PATH)
        except StorageError as error:
            print(error)  # файл битый — работаем поверх него
            data = {}
        if data and data.get("base_code") == base:
            print(f"Беру курсы из кэша (файлу ещё нет {CACHE_TTL // 3600} ч).")
            return data
        if data:
            print(f"В кэше курс для {data['base_code']}, "
                  f"запрошен {base} — обновляю с API.")
    else:
        print("Кэша нет или ему больше суток — обновляю с API.")
    try:
        data = get_currency_rates(base)
    except ApiError as error:
        print(error)
        return {}
    try:
        save_to_file(data, DEFAULT_PATH)
        print(f"Данные сохранены в {DEFAULT_PATH}.")
    except StorageError as error:
        print(error)
    return data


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


def convert(data: dict):
    """Конвертер суммы: из валюты в валюту, 4 знака после запятой."""
    rates = data.get("rates") or data.get("conversion_rates") or {}
    currency_from = input("Из какой валюты (код, например EUR): "
                          ).strip().upper()
    currency_to = input("В какую валюту (код, например GBP): "
                        ).strip().upper()

    # Валидация кодов по списку поддерживаемых валют из ответа API
    for code in (currency_from, currency_to):
        if code not in rates:
            print(f"Код {code} не входит в список поддерживаемых валют "
                  f"(всего доступно {len(rates)}).")
            return
    try:
        amount = float(input("Сумма: ").strip().replace(",", "."))
    except ValueError:
        print("Сумма должна быть числом, например 5 или 12.5.")
        return

    # Курс из валюты А в валюту Б = rates[Б] / rates[А]
    result = amount * rates[currency_to] / rates[currency_from]
    print(f"{amount} {currency_from} = {result:.4f} {currency_to}")


def main():
    """Главное меню программы."""
    print("=== Конвертер валют (Exchange Rate API) ===")
    data = {}
    while True:
        print("\nМеню:")
        print("1 — показать курсы валют")
        print("2 — конвертировать сумму")
        print("0 — выход")
        choice = input("Выбери пункт: ").strip()
        if choice == "0":
            print("Пока!")
            return
        if choice == "1":
            base = input("Введи базовую валюту (например, USD): "
                         ).strip().upper()
            if not base:
                print("Код валюты не введён.")
                continue
            data = get_rates(base)
            if data:
                show_rates(data, base)
        elif choice == "2":
            if not data:
                base = input("Сначала введи базовую валюту (например, USD): "
                             ).strip().upper()
                data = get_rates(base) if base else {}
            if data:
                convert(data)
        else:
            print("Такого пункта нет, попробуй ещё раз.")


if __name__ == "__main__":
    main()
