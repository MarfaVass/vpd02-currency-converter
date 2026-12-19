"""Интерфейс конвертера валют (урок VPd02, продвинутая версия).

Сверх ДЗ: цветной вывод, аргументы командной строки, режим «Вклад»
(задача из урока), журнал истории и графики курса.
"""

import argparse

import colorama
from colorama import Fore, Style

from api_client import ApiError, get_currency_rates, get_history
from converter import get_rates_map, convert_amount, unsupported_codes
from deposits import (DEPOSITS_PATH, deposit_rows, load_deposits,
                      open_deposit, record_values)
from journal import append_rate_point, read_points
from plots import plot_from_history, plot_from_journal
from storage import CACHE_TTL, DEFAULT_PATH, is_cache_fresh, read_from_file
from storage import save_to_file as save_cache
from ui import banner, err, info, ok, print_rates, warn

FAVORITE_CURRENCIES = ["RUB", "EUR", "GBP"]

MENU_TEXT = """
Меню:
  1 — курсы валют
  2 — конвертер суммы
  3 — вклады
  4 — график курса
  0 — выход
"""


def get_rates(base: str) -> dict:
    """Вернуть данные для base: из кэша (<24 ч), иначе свежий запрос.

    При каждом свежем обновлении дописывает точку в журнал истории
    и записывает рублёвую стоимость открытых вкладов.
    """
    if is_cache_fresh(DEFAULT_PATH):
        try:
            data = read_from_file(DEFAULT_PATH)
        except Exception as error:
            warn(f"Файл кэша не читается ({error}) — работаем поверх него.")
            data = {}
        if data and data.get("base_code") == base:
            ok(f"Беру курсы из кэша (файлу ещё нет {CACHE_TTL // 3600} ч).")
            append_rate_point(base, get_rates_map(data))
            return data
        if data:
            info(f"В кэше курс для {data['base_code']}, "
                 f"запрошен {base} — обновляю с API.")
    else:
        info("Кэша нет или ему больше суток — обновляю с API.")
    try:
        data = get_currency_rates(base)
    except ApiError as error:
        err(str(error))
        return {}
    try:
        save_cache(data, DEFAULT_PATH)
        ok(f"Данные сохранены в {DEFAULT_PATH}.")
    except Exception as error:
        warn(str(error))
    rates = get_rates_map(data)
    append_rate_point(base, rates)
    try:
        deposits = load_deposits(DEPOSITS_PATH)
        record_values(deposits, rates)
    except Exception:
        pass  # вклады не должны ломать курс
    return data


def ensure_data(current: dict, base: str = "USD") -> dict:
    """Гарантировать, что есть актуальные данные (кэш или свежий запрос)."""
    if current:
        return current
    return get_rates(base)


def show_rates(data: dict):
    """Курсы избранных валют с цветной таблицей."""
    rates = get_rates_map(data)
    if not rates:
        warn("Курсы пустые.")
        return
    print_rates(rates, data.get("base_code", ""), FAVORITE_CURRENCIES)


def read_amount() -> float | None:
    """Прочитать сумму, объясняя ошибку вместо исключения."""
    raw = input("Сумма: ").strip().replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        err("Сумма должна быть числом, например 5 или 12.5.")
        return None


def do_convert(data: dict):
    """Конвертер суммы с валидацией кодов и цветным результатом."""
    rates = get_rates_map(data)
    currency_from = input("Из какой валюты (код, например EUR): "
                          ).strip().upper()
    currency_to = input("В какую валюту (код, например GBP): "
                        ).strip().upper()
    bad = unsupported_codes(rates, currency_from, currency_to)
    if bad:
        err(f"Код {', '.join(bad)} не входит в список поддерживаемых валют "
            f"(всего доступно {len(rates)}).")
        return
    amount = read_amount()
    if amount is None:
        return
    result = convert_amount(rates, currency_from, currency_to, amount)
    print(f"  {Fore.GREEN}{amount} {currency_from} = {result:.4f} "
          f"{currency_to}{Style.RESET_ALL}")


def do_deposits(data: dict) -> dict:
    """Подменю вкладов: открыть или посмотреть."""
    while True:
        print("\nВклады:")
        print("  1 — открыть вклад")
        print("  2 — посмотреть вклады")
        print("  0 — назад")
        choice = input("Выбери пункт: ").strip()
        if choice == "0":
            return data
        if choice == "1":
            data = ensure_data(data)
            rates = get_rates_map(data)
            if not rates:
                warn("Нет актуальных курсов — вклад пока не открыть.")
                continue
            currency = input("Валюта вклада (код, например EUR): "
                             ).strip().upper()
            if unsupported_codes(rates, currency):
                err(f"Код {currency} не входит в список поддерживаемых валют.")
                continue
            amount = read_amount()
            if amount is None:
                continue
            deposit = open_deposit(currency, amount, rates)
            info(f"Вклад открыт: {deposit['amount']} {deposit['currency']} "
                 f"≈ {deposit['opened_value_rub']:.2f} RUB на момент открытия.")
        elif choice == "2":
            data = ensure_data(data)
            rates = get_rates_map(data)
            try:
                deposits = load_deposits(DEPOSITS_PATH)
            except Exception as error:
                err(f"Файл вкладов не читается: {error}")
                continue
            if not rates or not deposits:
                warn("Вкладов пока нет.")
                continue
            rows = deposit_rows(deposits, rates)
            print(f"\n  {'открыт':<17}{'валюта':<8}{'сумма':>12}"
                  f"{'стоимость, RUB':>18}{'изменение':>14}")
            for row in rows:
                change = row["change_rub"]
                color = Fore.GREEN if change >= 0 else Fore.RED
                print(f"  {row['opened_at']:<17}{row['currency']:<8}"
                      f"{row['amount']:>12.2f}{row['value_rub']:>18.2f}"
                      f"{color}{change:>+14.2f}{Style.RESET_ALL}")
        else:
            warn("Такого пункта нет, попробуй ещё раз.")


def do_plots(data: dict) -> dict:
    """Подменю графика: по журналу программы или реальная история ЕЦБ."""
    print("\nГрафик курса:")
    print("  1 — по журналу этой программы (накапливается при обновлениях)")
    print("  2 — реальная дневная история (ЕЦБ, frankfurter.app)")
    choice = input("Выбери пункт: ").strip()
    if choice == "1":
        base = input("Базовая валюта (например, USD): ").strip().upper()
        currency = input("Валюта графика (например, RUB): ").strip().upper()
        points = read_points(base, currency)
        if len(points) < 2:
            warn("В журнале меньше двух точек — запусти обновление курсов "
                 "несколько раз (сервис меняет курсы раз в сутки).")
            return data
        path = plot_from_journal(points, base, currency)
        ok(f"График сохранён: {path}")
    elif choice == "2":
        currency_from = input("Из какой валюты (код, например EUR): "
                              ).strip().upper()
        targets_raw = input("В какие валюты, через запятую (например, "
                            "GBP.USD.JPY): ").strip().upper()
        targets = [code.strip() for code in targets_raw.replace(" ", ",").split(",") if code.strip()]
        if not targets:
            warn("Ни одной валюты не выбрано.")
            return data
        if "RUB" in targets or "RUB" == currency_from:
            warn("Курс RUB ЕЦБ перестал публиковать с 2022 года — "
                 "для истории возьми другую пару, например EUR/GBP.")
            return data
        days_raw = input("Период в днях (7 / 30 / 90 / 365): ").strip()
        try:
            days = max(1, min(int(days_raw), 2000))
        except ValueError:
            err("Период должен быть числом дней, например 30.")
            return data
        bad = unsupported_codes(get_rates_map(data), currency_from,
                                *targets) if data else []
        try:
            history = get_history(currency_from, targets, days=days)
            path = plot_from_history(history, currency_from, targets)
            ok(f"График сохранён: {path} "
               f"({len(history)} дневных точек, валют: {len(targets)}).")
        except ApiError as error:
            err(str(error))
        if bad:
            info(f"Напоминание: {', '.join(bad)} нет в текущем кэше курсов.")
        if bad:
            info(f"Напоминание: {', '.join(bad)} нет в текущем кэше курсов.")
    else:
        warn("Такого пункта нет, попробуй ещё раз.")
    return data


def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="Конвертер валют (Exchange Rate API, урок VPd02)")
    parser.add_argument("--base", default=None,
                        help="показать курсы для базовой валюты и выйти")
    parser.add_argument("--from", dest="currency_from", default=None,
                        help="разовая конвертация: валюта из которой")
    parser.add_argument("--to", dest="currency_to", default=None,
                        help="разовая конвертация: валюта в которую")
    parser.add_argument("--amount", type=float, default=None,
                        help="разовая конвертация: сумма")
    parser.add_argument("--no-color", action="store_true",
                        help="выводить без цветов")
    return parser.parse_args()


def one_shot(args: argparse.Namespace):
    """Разовые команды из аргументов: курсы или конвертация без меню."""
    if args.base:
        data = get_rates(args.base)
        if data:
            show_rates(data)
        return
    if args.currency_from or args.currency_to or args.amount is not None:
        if not (args.currency_from and args.currency_to
                and args.amount is not None):
            err("Для конвертации нужны все три аргумента: "
                "--from, --to, --amount.")
            return
        data = get_rates("USD")
        rates = get_rates_map(data)
        if not rates:
            return
        bad = unsupported_codes(rates, args.currency_from, args.currency_to)
        if bad:
            err(f"Код {', '.join(bad)} не входит в список поддерживаемых "
                f"валют (всего доступно {len(rates)}).")
            return
        result = convert_amount(rates, args.currency_from, args.currency_to,
                                args.amount)
        print(f"{args.amount} {args.currency_from} = {result:.4f} "
              f"{args.currency_to}")


def main():
    """Точка входа: аргументы — разовые команды, иначе интерактивное меню."""
    args = parse_args()
    if args.no_color:
        # отключаем цветовую обёртку colorama, если терминал её не понимает
        colorama.deinit()
    if (args.base or args.currency_from or args.currency_to
            or args.amount is not None):
        one_shot(args)
        return

    banner("Конвертер валют (Exchange Rate API)")
    data = {}
    while True:
        print(MENU_TEXT)
        choice = input("Выбери пункт: ").strip()
        if choice == "0":
            print("Пока!")
            return
        if choice == "1":
            base = input("Введи базовую валюту (например, USD): "
                         ).strip().upper()
            if not base:
                warn("Код валюты не введён.")
                continue
            new_data = get_rates(base)
            if new_data:
                data = new_data
                show_rates(data)
        elif choice == "2":
            data = ensure_data(data)
            if get_rates_map(data):
                do_convert(data)
        elif choice == "3":
            data = do_deposits(data)
        elif choice == "4":
            data = do_plots(data)
        else:
            warn("Такого пункта нет, попробуй ещё раз.")


if __name__ == "__main__":
    main()
