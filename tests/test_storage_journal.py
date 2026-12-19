"""Тесты кэша (storage.py) и журнала истории (journal.py)."""


import pytest

import journal as journal
import storage as storage
from storage import StorageError

SAMPLE = {"result": "success", "base_code": "USD",
          "rates": {"RUB": 83.27, "EUR": 0.93, "GBP": 0.78}}


def test_cache_roundtrip(tmp_path):
    """Критерий приёмки: файл корректно создаётся и читается."""
    path = tmp_path / "currency_rate.json"
    storage.save_to_file(SAMPLE, str(path))
    assert storage.read_from_file(str(path)) == SAMPLE


def test_cache_pretty_format(tmp_path):
    """Формат: отступ 4, кириллица не экранирована."""
    path = tmp_path / "currency_rate.json"
    storage.save_to_file({"note": "курсы"}, str(path))
    text = path.read_text(encoding="utf-8")
    assert text.startswith("{\n    \"note\": \"курсы\"")


def test_cache_fresh(tmp_path):
    """Свежий файл проходит проверку, отсутствующий и старый — нет."""
    path = tmp_path / "cache.json"
    assert storage.is_cache_fresh(str(path)) is False
    storage.save_to_file(SAMPLE, str(path))
    assert storage.is_cache_fresh(str(path)) is True
    assert storage.is_cache_fresh(str(path), max_age=0) is False


def test_cache_corrupted_raises(tmp_path):
    """Битый JSON даёт StorageError, а не TypeError."""
    path = tmp_path / "cache.json"
    path.write_text("{ битый json", encoding="utf-8")
    with pytest.raises(StorageError):
        storage.read_from_file(str(path))


def test_journal_append_and_read(tmp_path, monkeypatch):
    """Точка истории дописывается и читается обратно по нужной паре."""
    path = tmp_path / "history.jsonl"
    monkeypatch.setattr(journal, "JOURNAL_PATH", str(path))
    journal.append_rate_point("USD", SAMPLE["rates"], path=str(path))
    journal.append_rate_point("EUR", SAMPLE["rates"], path=str(path))
    points = journal.read_points("USD", "RUB", path=str(path))
    assert len(points) == 1
    assert points[0]["rates"]["RUB"] == SAMPLE["rates"]["RUB"]
