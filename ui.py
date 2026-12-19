"""Цветной вывод интерфейса (colorama)."""

from colorama import Fore, Style, init

init(autoreset=True)


def info(text: str):
    """Нейтральное сообщение."""
    print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")


def ok(text: str):
    """Сообщение об успехе."""
    print(f"{Fore.GREEN}{text}{Style.RESET_ALL}")


def err(text: str):
    """Сообщение об ошибке."""
    print(f"{Fore.RED}{text}{Style.RESET_ALL}")


def warn(text: str):
    """Предупреждение."""
    print(f"{Fore.YELLOW}{text}{Style.RESET_ALL}")


def banner(title: str):
    """Заголовок программы."""
    print(f"{Fore.CYAN}=== {title} ==={Style.RESET_ALL}")


def print_rates(rates: dict, base: str, favorites: list):
    """Таблица курсов с выравниванием по колонкам."""
    print(f"\nКурсы относительно {base} ")
    for currency in favorites:
        rate = rates.get(currency)
        if rate is None:
            warn(f"  {currency}: нет в списке поддерживаемых валют")
        else:
            print(f"  1 {base} = {rate:<14.6f} {currency}")
