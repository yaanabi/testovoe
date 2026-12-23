# Спортивные тренировки — FastAPI + PostgreSQL

Небольшой учебный REST API: участники, тренировки и записи на занятия.
Ровно **10 бизнес-операций**. Swagger и OpenAPI предоставляются FastAPI отдельно.

## Запуск в Docker

Из папки проекта при запущенном Docker Desktop:

```sh
docker compose up --build -d
docker compose ps
```

- Swagger: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc
- OpenAPI: http://localhost:8001/openapi.json
- Пример ответа: http://localhost:8001/workouts

Два сервиса: `backend` (Python 3.12 + FastAPI) и `postgres` (PostgreSQL 16).
Порт API 8001 открыт только на локальном компьютере (внутри контейнера — 8000).
PostgreSQL доступен внутри сети Compose и локально на порту 5432.
В одном экземпляре PostgreSQL используются две базы: `workouts` — основная, `workouts_test` — тестовая.
Учебные реквизиты БД: пользователь `workouts`, пароль `workouts_dev`, база `workouts`.

```sh
docker compose logs backend
docker compose exec postgres psql -U workouts -d workouts -c '\dt'
docker compose down
```

`down` сохраняет том БД. SQL из `sql/001_init.sql` и `sql/002_create_test_db.sql` выполняется только при первой
инициализации пустого тома. Изменения SQL не применяются автоматически к существующей БД.
Если том был создан ранее и тестовой базы ещё нет, выполните один раз:

```powershell
docker compose exec postgres psql -U workouts -d postgres -c "CREATE DATABASE workouts_test OWNER workouts;"
```

## Как устроены данные

API использует PostgreSQL через SQLAlchemy Async и asyncpg. Изменения сохраняются в БД. Моки сохранены как исходные примеры, но не используются API.

| Таблица | Поля |
|---|---|
| `participants` | `id INTEGER`, `name VARCHAR(100)`, `email VARCHAR(255)`, `created_at TIMESTAMPTZ` |
| `workouts` | `id INTEGER`, `title VARCHAR(100)`, `trainer_name VARCHAR(100)`, `starts_at TIMESTAMPTZ`, `duration_minutes INTEGER`, `capacity INTEGER` |
| `registrations` | `id INTEGER`, `participant_id INTEGER`, `workout_id INTEGER`, `created_at TIMESTAMPTZ` |

Все поля NOT NULL. PK генерируются как IDENTITY. Email уникален.
`registrations.participant_id` → `participants.id`,
`registrations.workout_id` → `workouts.id`: связь многие ко многим.
Пара `(participant_id, workout_id)` уникальна. Продолжительность и вместимость > 0.
Удаление родительской строки с существующими записями запрещено внешними ключами.

API возвращает те же поля, что таблицы: целые числа остаются числами,
даты передаются строками ISO 8601 с часовым поясом. В POST не передаются id/created_at.
Проверяются уникальность email, существование связанных объектов, повторная запись и вместимость. Запись и изменение вместимости сериализуются блокировкой строки тренировки.

## Ручки

| Метод | Путь | Действие |
|---|---|---|
| GET | `/participants` | Список участников |
| POST | `/participants` | Создать участника |
| GET | `/participants/{id}` | Получить участника |
| GET | `/workouts` | Список тренировок |
| POST | `/workouts` | Создать тренировку |
| GET | `/workouts/{id}` | Получить тренировку |
| PATCH | `/workouts/{id}` | Обновить отдельные поля тренировки |
| GET | `/registrations` | Список записей |
| POST | `/registrations` | Записать участника |
| DELETE | `/registrations/{id}` | Отменить запись |

Фильтры: `/registrations?participant_id=1&workout_id=1`. Можно указать любой из
фильтров либо оба (условие AND). Отсутствие совпадений возвращает пустой список.

POST → 201, GET/PATCH → 200, DELETE → 204 без тела.
Ошибки: 404 — запрошенного объекта нет в БД; 409 — конфликт данных; 422 — неверный формат данных.
Неизвестные поля запрещены. PATCH не принимает null; пустой объект ничего не меняет.

## Примеры для Swagger

Создать участника (`POST /participants`):

```json
{"name": "Ольга", "email": "olga@example.com"}
```

Создать тренировку (`POST /workouts`):

```json
{
  "title": "Пилатес",
  "trainer_name": "Мария Иванова",
  "starts_at": "2027-01-22T18:00:00+05:00",
  "duration_minutes": 60,
  "capacity": 12
}
```

Пример записи участника (`POST /registrations`):

```json
{"participant_id": 2, "workout_id": 1}
```

Пример изменения вместимости (`PATCH /workouts/1`):

```json
{"capacity": 15}
```

## Локальный запуск

Python 3.12+; команды для PowerShell:

```powershell
# Для запуска вне Docker нужен доступный PostgreSQL с применённым SQL.
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8001
```

Если используете `uv`: `uv venv --python 3.12`, затем `uv pip install -r requirements.txt`.

## Файлы

- `app/main.py` — 10 обработчиков API.
- `app/schemas.py` — модели запросов и ответов Pydantic.
- `app/mocks.py` — готовые моки в обычных списках и словарях.
- `app/database.py` — подключение к PostgreSQL и управление сессиями.
- `app/models.py` — модели SQLAlchemy.
- `app/services.py` — бизнес-логика.
- `sql/001_init.sql` — схема PostgreSQL, ограничения и индекс.
- `sql/002_create_test_db.sql` — создание тестовой базы данных.
- `tests/` — unit- и интеграционные тесты.
- `Dockerfile`, `compose.yaml` — контейнеры.

## Тесты и Allure (PowerShell)

Запуск приложения и всех 24 тестов (14 unit-тестов и 10 интеграционных):

```powershell
docker compose up -d --build --wait
python -m pip install -r requirements-dev.txt
python -m pytest -v --alluredir=allure-results --clean-alluredir
```

Интеграционные тесты используют базу `workouts_test` в основном контейнере PostgreSQL.
Для каждого теста создаётся отдельная схема, которая удаляется после завершения теста.
Переменную `TEST_DATABASE_URL` вручную задавать не требуется. При необходимости её можно переопределить.

Запуск только unit-тестов (без PostgreSQL):

```powershell
python -m pytest tests/test_services.py -v
```

Просмотр отчёта Allure через Docker без установки Allure CLI и Java:

```powershell
docker run -d --name allure-dashboard -p 127.0.0.1:5050:5050 -e CHECK_RESULTS_EVERY_SECONDS=3 -v "${PWD}/allure-results:/app/allure-results" frankescobar/allure-docker-service
```

Отчёт: http://localhost:5050/allure-docker-service/latest-report

При повторном запуске тестов отчёт обновляется автоматически. Для запуска ранее созданного контейнера используйте `docker start allure-dashboard`.

При наличии установленного Allure CLI отчёт также можно открыть командой `allure serve allure-results`.
