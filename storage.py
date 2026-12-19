"""Кэш курсов валют в JSON-файле (урок VPd02, средний уровень).

Отдельный модуль для чтения/записи файла и проверки свежести кэша.
"""

import json
import os
import time

DEFAULT_PATH = "currency_rate.json"
CACHE_TTL = 24 * 60 * 60  # срок жизни кэша: 24 часа


class StorageError(Exception):
    """Ошибка работы с файлом кэша."""


def save_to_file(data: dict, path: str = DEFAULT_PATH):
    """Сохранить ответ API в JSON-файл (кэш)."""
    try:
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
    except OSError as error:
        raise StorageError(f"Не удалось сохранить файл: {error}") from error


def read_from_file(path: str = DEFAULT_PATH) -> dict:
    """Прочитать кэш из JSON-файла."""
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise StorageError(f"Не удалось прочитать файл кэша: {error}") from error


def is_cache_fresh(path: str = DEFAULT_PATH,
                   max_age: int = CACHE_TTL) -> bool:
    """Свеж ли кэш: файл существует и моложе max_age секунд (24 ч)."""
    if not os.path.exists(path):
        return False
    file_age = time.time() - os.path.getmtime(path)
    return file_age < max_age
