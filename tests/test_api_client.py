"""Тесты API-клиента на подменённых ответах (без реальной сети)."""

from types import SimpleNamespace

import pytest
import requests

import api_client
from api_client import ApiError, get_currency_rates


def fake_response(status_code=200, body=None):
    return SimpleNamespace(status_code=status_code,
                           json=lambda: body or {})


def test_success_returns_dict(monkeypatch):
    """Успешный ответ возвращается целиком (словарём, не print)."""
    body = {"result": "success", "base_code": "USD", "rates": {"RUB": 83.27}}
    monkeypatch.setattr(requests, "get",
                        lambda url, timeout: fake_response(200, body))
    assert get_currency_rates("USD") == body


def test_error_type_raises(monkeypatch):
    """HTTP 200 + result=error → ApiError с текстом ошибки (unsupported-code)."""
    monkeypatch.setattr(
        requests, "get",
        lambda url, timeout: fake_response(200, {"result": "error",
                                                 "error-type": "unsupported-code"}))
    with pytest.raises(ApiError) as caught:
        get_currency_rates("SSS")
    assert "unsupported-code" in str(caught.value)


def test_bad_status_raises(monkeypatch):
    """Код ответа кроме 200 → ApiError."""
    monkeypatch.setattr(requests, "get",
                        lambda url, timeout: fake_response(500))
    with pytest.raises(ApiError):
        get_currency_rates("USD")


def test_network_error_raises(monkeypatch):
    """Сбой сети → ApiError, а не стектрейс."""
    def broken_get(url, timeout):
        raise requests.ConnectionError("нет сети")
    monkeypatch.setattr(requests, "get", broken_get)
    with pytest.raises(ApiError):
        get_currency_rates("USD")


def test_url_uses_f_string_and_base(monkeypatch):
    """Код валюты попадает в конец URL (f-строка из ДЗ)."""
    captured = {}

    def capture_get(url, timeout):
        captured["url"] = url
        return fake_response(200, {"rates": {}})

    monkeypatch.setattr(requests, "get", capture_get)
    get_currency_rates("EUR")
    assert captured["url"] == "https://open.er-api.com/v6/latest/EUR"
