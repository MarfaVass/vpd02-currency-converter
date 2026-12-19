"""Построение графиков курса (matplotlib, сохранение в PNG).

Два вида: линия по одному ряду (журнал программы) и мульти-график
с несколькими валютами на одном поле (история ЕЦБ).
"""

import os

import matplotlib
matplotlib.use("Agg")  # рендерим в файл, окно не нужно
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from datetime import datetime

PLOTS_DIR = "plots"

AXIS_FMT_JOURNAL = "%d.%m.%y %H:%M"   # точки журнала различаются часами
AXIS_FMT_DAILY = "%d.%m.%Y"           # дневные точки истории


def _ensure_dir() -> str:
    os.makedirs(PLOTS_DIR, exist_ok=True)
    return PLOTS_DIR


def _finish(ax, dates, title: str, filename: str, date_fmt: str) -> str:
    """Подписи осей, сохранение; возвращает путь к PNG."""
    ax.set_title(f"{title}\n"
                 f"({dates[0]:%d.%m.%Y} — {dates[-1]:%d.%m.%Y})",
                 fontsize=11)
    ax.set_ylabel("Курс")
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter(date_fmt))
    ax.get_figure().autofmt_xdate(rotation=45)
    ax.get_figure().tight_layout()
    out_dir = _ensure_dir()
    path = os.path.join(out_dir, filename)
    ax.get_figure().savefig(path, dpi=130)
    plt.close(ax.get_figure())
    return path


def plot_from_journal(points: list, base: str, currency: str) -> str:
    """График по журналу этой программы (history.jsonl)."""
    dates = [datetime.fromisoformat(p["ts"]) for p in points]
    values = [p["rates"][currency] for p in points]
    title = f"{base} → {currency}: журнал программы ({len(points)} точек)"
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(dates, values, color="#1f77b4", linewidth=2, marker="o",
            markersize=4)
    return _finish(ax, dates, title, f"journal_{base}_{currency}.png",
                   AXIS_FMT_JOURNAL)


def plot_from_journal_multi(points: list, base: str,
                            currencies: list) -> str:
    """Мульти-график по журналу: несколько валют на одном поле."""
    currencies = list(currencies)
    dates = [datetime.fromisoformat(p["ts"]) for p in points]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for code in currencies:
        ax.plot(dates, [p["rates"][code] for p in points],
                linewidth=2, marker="o", markersize=4, label=code)
    ax.legend(title="Курс к " + base)
    title = (f"Курсы к {base}: {', '.join(currencies)} — "
             f"журнал программы ({len(points)} точек)")
    return _finish(ax, dates, title,
                   f"journal_{base}_{'_'.join(currencies)}.png",
                   AXIS_FMT_JOURNAL)


def plot_from_history(rates_by_date: dict, currency_from: str,
                      currency_to) -> str:
    """График дневной истории ЕЦБ (frankfurter: {дата: {код: курс}}).

    currency_to — один код или список: линия на каждую валюту.
    """
    targets = list(currency_to) if isinstance(currency_to, (list, tuple)) \
        else [currency_to]
    days = sorted(rates_by_date)
    dates = [datetime.fromisoformat(day) for day in days]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for code in targets:
        ax.plot(dates, [rates_by_date[day][code] for day in days],
                linewidth=2, marker="o", markersize=4, label=code)
    ax.legend(title="Курс к " + currency_from)
    title = (f"Курсы к {currency_from}: {', '.join(targets)} — "
             f"дневная история (данные ЕЦБ, frankfurter.app)")
    return _finish(ax, dates, title,
                   f"history_{currency_from}_{'_'.join(targets)}.png",
                   AXIS_FMT_DAILY)
