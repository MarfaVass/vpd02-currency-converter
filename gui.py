"""Графический интерфейс конвертера валют (урок VPd02, бонус).

Одно окно на ttkbootstrap (тема superhero) с вкладками:
Курсы (таблица всех курсов), Конвертер (кросс-курс с суммой),
Вклады (рублёвый трекинг учебной задачи), График (журнал или ЕЦБ).
Файлы данных те же, что у консольной версии, поэтому GUI и CLI совместимы.
"""

import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttkb
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates

from api_client import ApiError, get_currency_rates, get_history
from converter import convert_amount, get_rates_map, unsupported_codes
from deposits import (DEPOSITS_PATH, deposit_rows, load_deposits,
                      open_deposit, record_values)
from journal import append_rate_point
from storage import (CACHE_TTL, DEFAULT_PATH, StorageError, is_cache_fresh,
                     read_from_file)
from storage import save_to_file as save_cache

FAVORITE_CURRENCIES = ["RUB", "EUR", "GBP"]


# ---------- работа с данными (без print, сообщения уходят в статус-бар) ----

def load_cached() -> dict:
    """Прочитать кэш, если он свеж; иначе пустой словарь."""
    if is_cache_fresh(DEFAULT_PATH):
        try:
            data = read_from_file(DEFAULT_PATH)
            if data:
                return data
        except StorageError:
            pass
    return {}


def load_data(force: bool = False) -> tuple[dict, str, str]:
    """Вернуть (данные, сообщение для статус-бара, уровень ok/info/err)."""
    if not force:
        data = load_cached()
        if data:
            append_rate_point(data["base_code"], get_rates_map(data))
            return (data,
                    f"Курсы из кэша, обновлены {data.get('time_last_update_utc')}"
                    f" (кэш живёт {CACHE_TTL // 3600} ч).", "ok")
    return force_load("USD")


def force_load(base: str) -> tuple[dict, str, str]:
    """Принудительный запрос к API. Используется кнопкой «Обновить»."""
    try:
        data = get_currency_rates(base)
    except ApiError as error:
        return {}, str(error), "err"
    try:
        save_cache(data, DEFAULT_PATH)
    except StorageError as error:
        return data, f"Курсы получены, но файл не сохранился: {error}", "warn"
    rates = get_rates_map(data)
    append_rate_point(base, rates)
    try:
        record_values(load_deposits(DEPOSITS_PATH), rates)
    except (OSError, ValueError):
        pass  # история вкладов не критична для курсов
    return (data, f"Курсы обновлены с API: {data.get('time_last_update_utc')}",
            "ok")


# ---------- окно -----------------------------------------------------------

class CurrencyApp(ttkb.Window):
    """Главное окно приложения."""

    def __init__(self):
        super().__init__(themename="superhero", title="Конвертер валют — VPd02",
                         size=(940, 660), minsize=(880, 620))
        self.data: dict = {}
        self.status = tk.StringVar(value="Загружаю курсы…")
        self._build_statusbar()
        self._build_tabs()

        data, message, level = load_data()
        self.apply_data(data, message, level)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    # статус-бар
    def _build_statusbar(self):
        bar = ttkb.Frame(self, padding=(10, 4))
        bar.pack(side="bottom", fill="x")
        self.status_label = ttkb.Label(bar, textvariable=self.status,
                                       bootstyle="secondary")
        self.status_label.pack(side="left", fill="x", expand=True)

    def _build_tabs(self):
        notebook = ttkb.Notebook(self, padding=6)
        notebook.pack(fill="both", expand=True)
        self.tab_rates = ttkb.Frame(notebook, padding=10)
        self.tab_convert = ttkb.Frame(notebook, padding=10)
        self.tab_deposits = ttkb.Frame(notebook, padding=10)
        self.tab_plots = ttkb.Frame(notebook, padding=10)
        notebook.add(self.tab_rates, text="  Курсы  ")
        notebook.add(self.tab_convert, text="  Конвертер  ")
        notebook.add(self.tab_deposits, text="  Вклады  ")
        notebook.add(self.tab_plots, text="  График  ")

        # переменные выбора валют
        rate_currency = tk.StringVar(value="USD")
        from_currency = tk.StringVar(value="EUR")
        to_currency = tk.StringVar(value="GBP")
        amount = tk.StringVar(value="100")
        deposit_currency = tk.StringVar(value="EUR")
        deposit_amount = tk.StringVar(value="100")
        plot_currency_from = tk.StringVar(value="USD")
        self._build_rates_tab(rate_currency)
        self._build_convert_tab(from_currency, to_currency, amount)
        self._build_deposits_tab(deposit_currency, deposit_amount)
        self._build_plots_tab(plot_currency_from)

    # вкладка «Курсы»
    def _build_rates_tab(self, rate_currency):
        top = ttkb.Frame(self.tab_rates)
        top.pack(fill="x", pady=(0, 8))
        ttkb.Label(top, text="Базовая валюта:").pack(side="left")
        rate_currency_cb = self._currency_box(top, rate_currency, width=10)
        rate_currency_cb.pack(side="left", padx=6)
        ttkb.Button(top, text="Показать", bootstyle="primary",
                    command=lambda: self.change_base(rate_currency.get())
                    ).pack(side="left", padx=4)
        ttkb.Button(top, text="🔄 Обновить с API", bootstyle="info",
                    command=lambda: self.refresh()
                    ).pack(side="left", padx=4)
        self.rates_hint = ttkb.Label(
            self.tab_rates,
            text="Таблица: избранные валюты сверху, остальные по алфавиту.",
            bootstyle="secondary")
        self.rates_hint.pack(anchor="w", pady=(0, 6))

        columns = ("code", "rate", "name")
        self.rates_tree = ttkb.Treeview(self.tab_rates, columns=columns,
                                        show="headings", height=18)
        self.rates_tree.heading("code", text="Код")
        self.rates_tree.heading("rate", text="Курс")
        self.rates_tree.heading("name", text="Примечание")
        self.rates_tree.column("code", width=90, anchor="center")
        self.rates_tree.column("rate", width=220, anchor="e")
        self.rates_tree.column("name", width=200, anchor="center")
        scroll = ttkb.Scrollbar(self.tab_rates, command=self.rates_tree.yview)
        self.rates_tree.configure(yscrollcommand=scroll.set)
        self.rates_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")

    # вкладка «Конвертер»
    def _build_convert_tab(self, from_currency, to_currency, amount):
        frame = ttkb.Labelframe(self.tab_convert, text="Кросс-курс",
                                padding=12)
        frame.pack(fill="x")
        ttkb.Label(frame, text="Из валюты:").grid(row=0, column=0,
                                                  sticky="w", pady=4)
        self._currency_box(frame, from_currency).grid(row=0, column=1,
                                                      sticky="w", padx=6)
        ttkb.Label(frame, text="В валюту:").grid(row=0, column=2,
                                                 sticky="w", pady=4)
        self._currency_box(frame, to_currency).grid(row=0, column=3,
                                                    sticky="w", padx=6)
        ttkb.Label(frame, text="Сумма:").grid(row=1, column=0, sticky="w",
                                              pady=4)
        ttkb.Entry(frame, textvariable=amount, width=14).grid(
            row=1, column=1, sticky="w", padx=6)
        result = ttkb.Label(frame, text="—", font=("Segoe UI", 16),
                            bootstyle="success")
        result.grid(row=1, column=2, columnspan=2, sticky="w", padx=6)
        self.convert_result = result

        ttkb.Button(frame, text="Конвертировать", bootstyle="primary",
                    command=lambda: self.do_convert(from_currency.get(),
                                                    to_currency.get(),
                                                    amount.get())
                    ).grid(row=2, column=0, columnspan=4, pady=(8, 0),
                           sticky="w")

        note = ttkb.Label(self.tab_convert,
                          text="Курс считается по данным вкладки «Курсы» "
                               "(кросс-курс через любую базу).",
                          bootstyle="secondary")
        note.pack(anchor="w", pady=(6, 0))

    # вкладка «Вклады»
    def _build_deposits_tab(self, deposit_currency, deposit_amount):
        frame = ttkb.Labelframe(self.tab_deposits,
                                text="Открыть вклад (учебная задача урока: "
                                     "вклад и его отношение к рублю)",
                                padding=12)
        frame.pack(fill="x")
        ttkb.Label(frame, text="Валюта:").grid(row=0, column=0, sticky="w")
        self._currency_box(frame, deposit_currency).grid(
            row=0, column=1, sticky="w", padx=6)
        ttkb.Label(frame, text="Сумма:").grid(row=0, column=2, sticky="w")
        ttkb.Entry(frame, textvariable=deposit_amount, width=14).grid(
            row=0, column=3, sticky="w", padx=6)
        ttkb.Button(frame, text="Открыть", bootstyle="primary",
                    command=lambda: self.open_deposit(deposit_currency.get(),
                                                      deposit_amount.get())
                    ).grid(row=0, column=4, padx=6)
        self.deposit_message = ttkb.Label(frame, text="",
                                          bootstyle="success")
        self.deposit_message.grid(row=1, column=0, columnspan=5, sticky="w",
                                  pady=(6, 0))

        tree_frame = ttkb.Frame(self.tab_deposits)
        tree_frame.pack(fill="both", expand=True, pady=(10, 0))
        columns = ("opened", "currency", "value", "change")
        self.deposits_tree = ttkb.Treeview(tree_frame, columns=columns,
                                           show="headings", height=9)
        for cid, title, width, anchor in (
                ("opened", "Открыт", 170, "center"),
                ("currency", "Валюта", 90, "center"),
                ("value", "Стоимость, RUB", 160, "e"),
                ("change", "Изменение, RUB", 160, "e")):
            self.deposits_tree.heading(cid, text=title)
            self.deposits_tree.column(cid, width=width, anchor=anchor)
        self.deposits_tree.tag_configure("profit", foreground="#22c55e")
        self.deposits_tree.tag_configure("loss", foreground="#ef4444")
        scroll = ttkb.Scrollbar(tree_frame,
                                command=self.deposits_tree.yview)
        self.deposits_tree.configure(yscrollcommand=scroll.set)
        self.deposits_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")

        ttkb.Button(self.tab_deposits, text="Обновить стоимость",
                    bootstyle="info",
                    command=lambda: self.refresh_deposits()
                    ).pack(anchor="w", pady=(8, 0))

    # вкладка «График»
    PERIODS = [("7 дней", 7), ("30 дней", 30), ("3 месяца", 90),
               ("1 год", 365)]

    def _build_plots_tab(self, plot_currency_from):
        frame = ttkb.Frame(self.tab_plots)
        frame.pack(fill="x")
        ttkb.Label(frame, text="Базовая валюта:").pack(side="left")
        self._currency_box(frame, plot_currency_from).pack(side="left",
                                                           padx=6)
        ttkb.Label(frame, text="Период:").pack(side="left", padx=(6, 0))
        period_var = tk.StringVar(value="30 дней")
        ttkb.Combobox(frame, textvariable=period_var, state="readonly",
                      width=10, values=[name for name, _ in self.PERIODS],
                      ).pack(side="left", padx=6)
        ttkb.Button(frame, text="Построить (ЕЦБ)", bootstyle="info",
                    command=lambda: self.plot_history(
                        plot_currency_from.get(), period_name=period_var.get())
                    ).pack(side="left", padx=6)

        # свой диапазон дат вместо списка периодов
        dates_frame = ttkb.Labelframe(self.tab_plots,
                                      text="Или свой диапазон "
                                           "(дд.мм.гггг, начиная с 1999 г.)",
                                      padding=8)
        dates_frame.pack(fill="x", pady=(6, 0))
        ttkb.Label(dates_frame, text="С даты:").pack(side="left")
        self.plot_start = tk.StringVar()
        ttkb.Entry(dates_frame, textvariable=self.plot_start,
                   width=12).pack(side="left", padx=6)
        ttkb.Label(dates_frame, text="По дату (пусто = сегодня):"
                   ).pack(side="left")
        self.plot_end = tk.StringVar()
        ttkb.Entry(dates_frame, textvariable=self.plot_end,
                   width=12).pack(side="left", padx=6)
        ttkb.Button(dates_frame, text="Построить по датам", bootstyle="info",
                    command=lambda: self.plot_history(
                        plot_currency_from.get(), custom=True)
                    ).pack(side="left", padx=6)

        # список валют с множественным выбором: линия на каждую
        list_frame = ttkb.Labelframe(self.tab_plots,
                                     text="Валюты на графике (Ctrl или клик "
                                          "чтобы отметить несколько)",
                                     padding=8)
        list_frame.pack(fill="both", pady=(6, 0))
        self.plot_targets = tk.Listbox(list_frame, selectmode="extended",
                                       height=6, exportselection=False)
        target_scroll = ttkb.Scrollbar(list_frame,
                                       command=self.plot_targets.yview)
        self.plot_targets.configure(yscrollcommand=target_scroll.set)
        self.plot_targets.pack(side="left", fill="both", expand=True)
        target_scroll.pack(side="left", fill="y")
        ttkb.Button(list_frame, text="Построить по выбранным",
                    bootstyle="info",
                    command=lambda: self.plot_history(
                        plot_currency_from.get(), from_selection=True)
                    ).pack(side="left", padx=6)

        self.plot_hint = ttkb.Label(
            self.tab_plots,
            text="Дневные справочные курсы ЕЦБ (frankfurter.app) — это "
                 "второй провайдер: историю основной API отдаёт только "
                 "на платных тарифах. RUB ЕЦБ не публикует с 2022 г.",
            bootstyle="secondary")
        self.plot_hint.pack(anchor="w", pady=(6, 0))

        self.plot_box = ttkb.Frame(self.tab_plots)
        self.plot_box.pack(fill="both", expand=True)

    def plot_history(self, currency_from, period_name=None, custom: bool = False,
                     from_selection: bool = False):
        """Построить график дневной истории внутри вкладки.

        currency_to берётся: из отмеченных строк списка (from_selection),
        из списка периодов (30 дней и т.п. — одна валюта не задаётся,
        поэтому по умолчанию EUR+GBP+JPY) или по датам.
        """
        from datetime import datetime as dt

        codes = sorted(get_rates_map(self.data).keys())
        chosen = [self.plot_targets.get(i)
                  for i in self.plot_targets.curselection()]

        # выбираем цель по способу построения
        targets = chosen if from_selection else None
        if from_selection and not targets:
            messagebox.showwarning("График", "Отметь хотя бы одну валюту "
                                             "в списке выбранных.")
            return
        if not targets:
            targets = [c for c in ("EUR", "GBP", "JPY") if c in codes] \
                or codes[:1]

        if "RUB" in targets or "RUB" == currency_from:
            messagebox.showwarning(
                "График", "Курс RUB ЕЦБ перестал публиковать с 2022 года — "
                "сними галочку с RUB или возьми другую базу.")
            return

        for widget in self.plot_box.winfo_children():
            widget.destroy()
        start_iso = end_iso = None
        if custom:
            raw_start = self.plot_start.get().strip()
            raw_end = self.plot_end.get().strip()
            try:
                start_iso = dt.strptime(raw_start, "%d.%m.%Y").date().isoformat()
            except ValueError:
                messagebox.showwarning(
                    "График", "Начальная дата должна быть в формате "
                              "дд.мм.гггг, например 01.01.2024.")
                return
            try:
                end_iso = dt.strptime(raw_end, "%d.%m.%Y").date().isoformat()
            except ValueError:
                end_iso = None  # можно оставить пустой: по текущий день
            if end_iso and end_iso < start_iso:
                messagebox.showwarning("График",
                                       "Конечная дата раньше начальной.")
                return
            title_suffix = f"{raw_start} — {raw_end or 'сегодня'}"
        else:
            title_suffix = period_name or "30 дней"
        try:
            history = get_history(currency_from, targets,
                                  days=dict(self.PERIODS).get(period_name, 30),
                                  start=start_iso, end=end_iso)
        except ApiError as error:
            messagebox.showwarning("График", str(error))
            return
        # даты обязательно datetime, а не строки — иначе ось рисует 1970 год
        days = sorted(history)
        dates = [dt.fromisoformat(day) for day in days]
        missing = [code for code in targets
                   if all(code not in history[d] for d in days)]
        if missing:
            messagebox.showwarning(
                "График",
                f"Для {', '.join(missing)} курсы не нашлись — линии без "
                f"них.")
        targets = [code for code in targets
                   if not all(code not in history[d] for d in days)]
        title = (f"Курсы к {currency_from}: {', '.join(targets)} — "
                 f"{title_suffix} (справочные курсы ЕЦБ)")
        self._draw_chart(dates,
                         {code: [history[day][code] for day in days]
                          for code in targets},
                         title, currency_from)

    def _draw_chart(self, dates, series: dict, title, base: str = ""):
        """Мульти-линии на одном поле: series = {код валюты: значения}."""
        fig = Figure(figsize=(7.4, 3.9), dpi=100)
        ax = fig.add_subplot(111)
        for code, values in series.items():
            ax.plot(dates, values, marker="o", markersize=3, linewidth=1.8,
                    label=code)
        ax.legend(title="Курс к " + (base or self.data.get("base_code", "")))
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis="x", labelsize=8)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m.%Y"))
        fig.autofmt_xdate(rotation=45)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.plot_box)
        canvas.draw()
        self._plot_canvas = canvas  # ссылка для скриншотов/тестов
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # выпадающий список валют (подсказки списком)
    def _currency_box(self, master, variable, width=12):
        values = sorted(get_rates_map(self.data).keys()) or ["USD", "EUR"]
        combo = ttkb.Combobox(master, textvariable=variable, state="readonly",
                              width=width, values=values)
        return combo

    # ---------- действия ----------
    def apply_data(self, data, message, level):
        """Обновить экранные данные после получения курсов."""
        self.data = data
        mapping = {"ok": "success", "info": "info", "warn": "warning",
                   "err": "danger"}
        self.status.set(message)
        self.status_label.configure(bootstyle=mapping.get(level, "secondary"))
        if not data:
            return
        rates = get_rates_map(data)
        self._refresh_currency_boxes()
        self._fill_targets_list(rates)
        self.show_rates(rates)
        self.refresh_deposits()

    def _fill_targets_list(self, rates: dict):
        """Заполнить список валют на вкладке «График»."""
        self.plot_targets.delete(0, tk.END)
        for code in sorted(rates.keys()):
            self.plot_targets.insert(tk.END, code)

    def change_base(self, base_value):
        """Смена базовой валюты: кэш той же базы, иначе запрос."""
        base = base_value.strip().upper()
        data = load_cached()
        if data and data.get("base_code") == base:
            self.apply_data(data, "Курс этой валюты уже в кэше.", "ok")
            return
        data, message, level = force_load(base)
        self.apply_data(data, message, level)

    def refresh(self):
        """Кнопка «Обновить с API» — запрос без проверок кэша."""
        base = self.data.get("base_code", "USD") if self.data else "USD"
        data, message, level = force_load(base)
        self.apply_data(data, message, level)

    def show_rates(self, rates):
        """Таблица курсов: избранное сверху, остальные по алфавиту."""
        self.rates_tree.heading("rate",
                                text=f"1 {self.data.get('base_code')} =")
        self.rates_tree.delete(*self.rates_tree.get_children())
        for currency in FAVORITE_CURRENCIES:
            if currency in rates:
                self.rates_tree.insert("", "end", tags=("fav",),
                                       values=(currency, rates[currency],
                                               "★ избранная"))
        for code, rate in sorted(rates.items(), key=lambda kv: kv[0]):
            if code in FAVORITE_CURRENCIES:
                continue
            self.rates_tree.insert("", "end",
                                   values=(code, rate, ""))
        self.rates_tree.tag_configure("fav", foreground="#facc15")

    def _refresh_currency_boxes(self):
        """Обновить списки подсказок во всех выпадающих списках."""
        values = sorted(get_rates_map(self.data).keys())
        for widget in (self.tab_rates, self.tab_convert, self.tab_deposits,
                       self.tab_plots):
            for combo in widget.winfo_children():
                if isinstance(combo, ttkb.Combobox):
                    combo.configure(values=values)
        # списки внутри Labelframe
        for frame in self.tab_convert.winfo_children() + \
                self.tab_deposits.winfo_children():
            if isinstance(frame, ttkb.Labelframe):
                for combo in frame.winfo_children():
                    if isinstance(combo, ttkb.Combobox):
                        combo.configure(values=values)

    def read_amount(self, raw):
        """Разобрать сумму; окно ошибки вместо исключения."""
        try:
            return float(raw.strip().replace(",", "."))
        except ValueError:
            messagebox.showwarning("Сумма", "Сумма должна быть числом, "
                                            "например 5 или 12.5.")
            return None

    def do_convert(self, currency_from, currency_to, raw_amount):
        """Кнопка «Конвертировать»."""
        rates = get_rates_map(self.data)
        bad = unsupported_codes(rates, currency_from, currency_to)
        if bad:
            messagebox.showwarning(
                "Конвертер",
                f"Код {', '.join(bad)} не входит в список поддерживаемых "
                f"валют.")
            return
        amount = self.read_amount(raw_amount)
        if amount is None:
            return
        result = convert_amount(rates, currency_from, currency_to, amount)
        self.convert_result.configure(
            text=f"{amount} {currency_from} = {result:.4f} {currency_to}")

    def open_deposit(self, currency, raw_amount):
        """Кнопка «Открыть вклад»."""
        rates = get_rates_map(self.data)
        if not rates:
            messagebox.showwarning("Вклады", "Нет актуальных курсов.")
            return
        if currency not in rates:
            messagebox.showwarning("Вклады",
                                   f"Код {currency} не поддерживается.")
            return
        amount = self.read_amount(raw_amount)
        if amount is None:
            return
        deposit = open_deposit(currency, amount, rates)
        self.deposit_message.configure(
            text=f"Вклад открыт: {amount} {currency} ≈ "
                 f"{deposit['opened_value_rub']:.2f} RUB на момент открытия.")
        self.refresh_deposits()

    def refresh_deposits(self):
        """Таблица вкладов с зелёным/красным изменением."""
        self.deposits_tree.delete(*self.deposits_tree.get_children())
        rates = get_rates_map(self.data)
        try:
            deposits = load_deposits(DEPOSITS_PATH)
        except (OSError, ValueError):
            deposits = []
        for row in deposit_rows(deposits, rates):
            tag = "profit" if row["change_rub"] >= 0 else "loss"
            self.deposits_tree.insert(
                "", "end", tags=(tag,),
                values=(row["opened_at"], row["currency"],
                        f"{row['value_rub']:.2f}",
                        f"{row['change_rub']:+.2f}"))


def main():
    """Точка входа GUI."""
    CurrencyApp().mainloop()


if __name__ == "__main__":
    main()
