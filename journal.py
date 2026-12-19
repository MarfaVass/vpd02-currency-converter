"""Журнал истории курсов (history.jsonl).

При каждом обновлении с API программа дописывает одну строку — точку
с курсами избранных валют. По журналу строится график курса.
"""

import json
import os
from datetime import datetime

JOURNAL_PATH = "history.jsonl"
TRACKED_CURRENCIES = ["RUB", "EUR", "GBP"]


def append_rate_point(base: str, rates: dict, path: str = JOURNAL_PATH):
    """Дописать точку истории: момент времени + курсы отслеживаемых валют."""
    point = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "base": base,
        "rates": {code: rates[code]
                  for code in TRACKED_CURRENCIES if code in rates},
    }
    try:
        with open(path, "a", encoding="utf-8") as file:
            file.write(json.dumps(point, ensure_ascii=False) + "\n")
    except OSError:
        pass  # журнал не должен ломать основную программу


def read_points(base: str, currency: str,
                path: str = JOURNAL_PATH) -> list:
    """Прочитать точки истории для пары (base -> currency)."""
    points = []
    try:
        with open(path, "r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                try:
                    point = json.loads(line)
                except json.JSONDecodeError:
                    continue  # битую строку пропускаем
                if point.get("base") == base \
                        and currency in point.get("rates", {}):
                    points.append(point)
    except OSError:
        return []  # журнала ещё нет
    return points
