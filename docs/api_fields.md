# 5 ключевых полей ответа latest (задание 1)

Документация: https://www.exchangerate-api.com/docs/overview
Эндпоинт курса: `GET https://open.er-api.com/v6/latest/{base}` (Open Access — без API-ключа).

Пример ответа разобран по полям:

| # | Поле | Что содержит |
|---|------|--------------|
| 1 | `result` | Статус операции: `"success"` или `"error"` (у Open Access успех + `provider`) |
| 2 | `time_last_update_utc` | Когда курсы обновлены последний раз, дата-строка UTC |
| 3 | `time_next_update_utc` | Когда будет следующее обновление курсов |
| 4 | `base_code` | Код базовой валюты, которую запрашивали (например, `"USD"`) |
| 5 | `conversion_rates` / `rates` | Объект с курсами базовой валюты ко всем остальным: `{"EUR": 0.93, ...}` |

## Нюанс, найденный при чтении документации

В документации стандартного эндпоинта (с API-ключом) курсы лежат в поле
**`conversion_rates`**, а бесплатный **Open Access** (`open.er-api.com`)
отдаёт те же курсы в поле **`rates`** — код проверяет оба поля:

```python
rates = data.get("rates") or data.get("conversion_rates") or {}
```

## Ошибки, описанные в документации

| error-type | Когда возникает |
|------------|-----------------|
| `unsupported-code` | Код валюты не входит в список поддерживаемых |
| `malformed-request` | URL не соответствует структуре запроса |
| `invalid-key` | API-ключ неверный |
| `inactive-account` | Почта аккаунта не подтверждена |
| `quota-reached` | Лимит запросов тарифа исчерпан |

Проверено на живом API: запрос `https://open.er-api.com/v6/latest/SSS`
возвращает HTTP 200, но тело `{"result":"error","error-type":"unsupported-code"}`
— поэтому код проверяет не только `status_code`, но и `result`.
