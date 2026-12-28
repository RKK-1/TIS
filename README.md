# СеверЛинк — микросервисный телеком-контур

Учебная система оператора связи: абоненты, учёт использования услуг и тарификация. Данные только синтетические.

## Сервисы

| Сервис | URL | Назначение |
|--------|-----|------------|
| Frontend | http://localhost:3080 | Кабинет оператора |
| Subscribers | http://localhost:5001 | Абоненты и статусы |
| Usage | http://localhost:5002 | Записи использования |
| Billing | http://localhost:5003 | Тарифы и начисления |

Swagger UI: `/api/docs` на каждом backend-сервисе
(http://localhost:5001/api/docs, :5002, :5003).  
Схема архитектуры: [docs/architecture.png](docs/architecture.png) ([SVG](docs/architecture.svg)).  
Диаграмма use case: [docs/use_cases.png](docs/use_cases.png) ([SVG](docs/use_cases.svg), тексты [use_cases.md](docs/use_cases.md)).  
Отчёт: [docs/REPORT.md](docs/REPORT.md), Word: [docs/REPORT.docx](docs/REPORT.docx).

## Схема взаимодействия

```
Frontend
  ├─→ Subscribers (абоненты)
  ├─→ Usage (usage-записи)
  │     ├─→ Subscribers (проверка active + tariff_code)
  │     └─→ Billing /internal/v1/rating-events
  └─→ Billing (тарифы, charges, summary)
```

## Правила тарификации

- Все суммы — целые минорные единицы (копейки), без float.
- **Голос:** `billed_units = ceil(секунды / 60)` → умножить на `voice_price_per_minute_minor`.
  - 1 с → 1 мин, 60 с → 1 мин, 61 с → 2 мин.
- **Данные:** `amount_minor = quantity_MB × data_price_per_mb_minor`.

## Запуск

```bash
# при нестабильном PyPI можно заранее скачать wheels:
# ./scripts/download_wheels.sh

docker compose up --build
```

После старта one-shot контейнер `seed` создаст тарифы `BASIC` / `PLUS` / `DATA-MAX`, абонентов `+7000…` и пачку usage-записей.

Кабинет: http://localhost:3080

## Frontend локально (чтобы TSX не «горели» красным)

Красные подчёркивания в `.tsx` обычно из‑за отсутствия `node_modules`: IDE не видит типы React.

```bash
cd frontend
npm install
```

После этого перезапустите TypeScript Server в Cursor (`TypeScript: Restart TS Server`). Для локальной разработки с proxy на API:

```bash
cd frontend
npm run dev
```

## Инициализация и просмотр БД

Каждый сервис при старте создаёт свою SQLite-схему (`db.create_all()`). Файлы БД живут в Docker volumes:

| Volume | Файл в контейнере | Сервис |
|--------|-------------------|--------|
| `telekom_subscribers-data` | `/data/subscribers.db` | Subscribers |
| `telekom_usage-data` | `/data/usage.db` | Usage |
| `telekom_billing-data` | `/data/billing.db` | Billing |

### Просмотр таблиц из консоли (через контейнер)

В образе нет CLI `sqlite3`, поэтому смотрим через Python.

**Список таблиц:**

```bash
docker compose exec subscribers python -c "
import sqlite3
c = sqlite3.connect('/data/subscribers.db')
print(c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall())
"

docker compose exec usage python -c "
import sqlite3
c = sqlite3.connect('/data/usage.db')
print(c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall())
"

docker compose exec billing python -c "
import sqlite3
c = sqlite3.connect('/data/billing.db')
print(c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall())
"
```

**Содержимое таблиц:**

```bash
# абоненты
docker compose exec subscribers python -c "
import sqlite3
c = sqlite3.connect('/data/subscribers.db')
c.row_factory = sqlite3.Row
for r in c.execute('SELECT * FROM subscribers'):
    print(dict(r))
"

# usage-записи
docker compose exec usage python -c "
import sqlite3
c = sqlite3.connect('/data/usage.db')
c.row_factory = sqlite3.Row
for r in c.execute('SELECT * FROM usage_records'):
    print(dict(r))
"

# тарифы, события, начисления
docker compose exec billing python -c "
import sqlite3
c = sqlite3.connect('/data/billing.db')
c.row_factory = sqlite3.Row
print('--- tariffs ---')
for r in c.execute('SELECT * FROM tariffs'):
    print(dict(r))
print('--- rating_events ---')
for r in c.execute('SELECT * FROM rating_events'):
    print(dict(r))
print('--- charges ---')
for r in c.execute('SELECT * FROM charges'):
    print(dict(r))
"
```

**Интерактивно:**

```bash
docker compose exec subscribers python
```

```python
import sqlite3
c = sqlite3.connect("/data/subscribers.db")
c.row_factory = sqlite3.Row
list(map(dict, c.execute("SELECT * FROM subscribers")))
```

Аналогично для `usage` (`/data/usage.db`) и `billing` (`/data/billing.db`).

### Скопировать .db на хост (GUI или локальный sqlite3)

```bash
# сначала создайте каталог — иначе docker compose cp упадёт
mkdir -p ./data

docker compose cp subscribers:/data/subscribers.db ./data/subscribers.db
docker compose cp usage:/data/usage.db ./data/usage.db
docker compose cp billing:/data/billing.db ./data/billing.db
```

Откройте файлы из `./data/` в [DB Browser for SQLite](https://sqlitebrowser.org/), DBeaver или расширении SQLite в IDE.

Локально через CLI (если установлен `sqlite3`):

```bash
sqlite3 ./data/subscribers.db
```

```sql
.tables
.headers on
.mode column
SELECT * FROM subscribers;
.quit
```

Локально без Docker задайте `DATABASE_URL`, например `sqlite:///subscribers.db`.

## Конфигурация

Скопируйте [.env.example](.env.example). Ключевые переменные:

- `DATABASE_URL`
- `SUBSCRIBERS_SERVICE_URL`
- `BILLING_SERVICE_URL`
- `REQUEST_TIMEOUT_SECONDS`

Реальные секреты в репозиторий не класть.

## Примеры HTTP

```bash
# Тариф
curl -s -X POST http://localhost:5003/api/v1/tariffs \
  -H 'Content-Type: application/json' \
  -d '{"code":"BASIC","voice_price_per_minute_minor":100,"data_price_per_mb_minor":10,"currency":"RUB"}'

# Абонент
curl -s -X POST http://localhost:5001/api/v1/subscribers \
  -H 'Content-Type: application/json' \
  -d '{"subscriber_number":"+70000000001","subscriber_reference":"subscriber-test-001","tariff_code":"BASIC"}'

# Usage (голос 61 сек → 2 минуты)
curl -s -X POST http://localhost:5002/api/v1/usage-records \
  -H 'Content-Type: application/json' \
  -H 'X-Correlation-ID: req-demo-001' \
  -d '{"usage_id":"6ea07812-e904-4a1e-a3a0-c735cb0ec6db","subscriber_id":1,"service_type":"voice","quantity":61,"unit":"SECOND","occurred_at":"2026-11-15T10:30:00Z"}'

# Сводка
curl -s http://localhost:5003/api/v1/subscribers/1/billing-summary
```

## Генератор синтетических CDR

```bash
pip install -r scripts/requirements.txt
python scripts/generate_usage.py --count 20
python scripts/generate_usage.py --dry-run --count 5
```

Повторный seed:

```bash
python scripts/seed_demo.py
```

## Тесты

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Идемпотентность

- Usage: повтор с тем же `usage_id` не создаёт вторую запись. Если статус `rating_pending`, выполняется повторная попытка тарификации с тем же идентификатором.
- Billing: повтор по `usage_id` / `event_id` возвращает существующее начисление, сумма сводки не растёт.

## Поведение при таймаутах

- Subscribers недоступен → Usage **отклоняет** приём записи (`SUBSCRIBERS_SERVICE_UNAVAILABLE`).
- Billing таймаут/недоступен → запись сохранена как `rating_pending`, ответ `202` с кодом `BILLING_SERVICE_TIMEOUT` / `BILLING_SERVICE_UNAVAILABLE`.
- Автоматическая доставка после таймаута в базовой версии не реализована; повтор — тем же `usage_id`.

## Безопасность (учебный контур)

- Нет IMSI/IMEI, геолокации, содержимого сообщений и номеров вызываемых абонентов.
- Ограничение размера тела запроса (`MAX_CONTENT_LENGTH`).
- История usage/charges ограничена `limit` (max 200).
- Внутренние ошибки БД клиенту не раскрываются.
- В логах — технические id (`usage_id`, `charge_id`, `correlation_id`), не телефонные номера.
