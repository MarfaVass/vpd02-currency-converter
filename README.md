# VPd02. Документация + форматы данных — конвертер валют

Домашнее задание урока VPd02: работа с документацией API и JSON на примере
сервиса Exchange Rate API (https://www.exchangerate-api.com/docs/overview).

## Документация, которую изучили

- **Overview** — разделы: стандартный API, Pair Conversion, Enriched Data (только платные тарифы), Historical Data (платные), Supported Codes, Quota.
- **Эндпоинт урока (Open Access)** — бесплатный, без API-ключа:
  `GET https://open.er-api.com/v6/latest/{base}`
- Ответ API — **JSON**: ключ всегда в двойных кавычках, значения — строка, число, `true`/`false`, массив `[]` или вложенный объект `{}`.

Пять ключевых полей ответа `latest` — в [docs/api_fields.md](docs/api_fields.md),
там же таблица ошибок API (`unsupported-code`, `invalid-key`, `quota-reached` и др.)
и найденный нюанс: у Open Access курсы лежат в поле `rates`, а в документации
стандартного эндпоинта — `conversion_rates`. Код проверяет оба поля.

## Структура проекта

```
vpd02_currency/
├── currency.py          # база: всё в одном файле (запрос, кэш на 24 ч, мини-CLI)
├── api_client.py        # средний: HTTP-клиент (только сеть)
├── storage.py           # средний: чтение/запись JSON-кэша и проверка свежести
├── cli.py               # средний: меню, конвертер суммы, валидация валют
├── docs/api_fields.md   # задание 1: пять ключевых полей ответа
├── currency_rate.json   # кэш (создаётся при первом запуске)
├── requirements.txt
└── screenshots/
```

## Запуск

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python currency.py    # базовый уровень
python cli.py         # средний уровень
```

## Что делает программа

- **currency.py (база):** ввод базовой валюты → GET-запрос → вывод курсов RUB, EUR, GBP; ответ сохраняется в `currency_rate.json` (`ensure_ascii=False`, `indent=4`); если файлу меньше 24 часов — курсы берутся из кэша, иначе — обновляются с API.
- **cli.py (средний):** то же + меню; п.2 — конвертер суммы (коды из→в и сумма, результат с 4 знаками после запятой, с проверкой, что оба кода входят в список поддерживаемых — `rates.keys()`).

## Критерии приёмки

| Критерий | Как выполнен |
|----------|--------------|
| Чистое окружение (venv, requests) | venv в папке проекта, зависимости — только requests |
| Корректное создание/чтение currency_rate.json | `storage.save_to_file` / `read_from_file`, кодировка utf-8 |
| USD→RUB и EUR→GBP одинаковы для кэша и свежего ответа | расчёт `rates[в] / rates[из]` один и тот же для обоих источников |
| Ошибки не падают стектрейсом | сеть / статус / `unsupported-code` / нечисловая сумма — все печатается человеко-читаемым текстом |

## Скриншоты

### Свежий запрос к API: сначала RUB, затем USD («обновляю с API»)

![Свежий запрос](screenshots/01_fresh_api_rub_usd.png)

### Кэш currency_rate.json — ответ API сохранён красиво (indent=4, utf-8)

![JSON-кэш](screenshots/02_currency_rate_json.png)

### cli.py берёт курсы из кэша — цифры совпадают со свежим ответом (RUB: 0.011232 EUR)

![Кэш](screenshots/03_cli_cache_hit.png)

### Конвертер суммы: 1000 EUR = 89031.3390 RUB (4 знака после запятой)

![Конвертер](screenshots/04_cli_convert.png)

### Ошибки объясняются словами, без стектрейса: unsupported-code от API и валидация кода

![Ошибки](screenshots/05_cli_errors.png)
