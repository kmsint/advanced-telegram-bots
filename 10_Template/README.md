# Шаблон бота: водяные знаки на фото

Учебный проект к финальному модулю курса «Шаблон и финальный проект»: бот принимает текст и фото, а отдельный воркер накладывает
текст на фото водяным знаком и возвращает результат. Все сервисы лежат в одном репозитории
ради компактности; в реальной работе у каждого сервиса обычно свой репозиторий.

Исходную версию шаблона написал [Arustinal](https://github.com/Arustinal/aiogram-gdk-course-example).

## Что внутри

| Каталог / файл | Что это |
|---|---|
| `bot/` | бот на aiogram 3 и aiogram-dialog: диалог, хендлеры, мидлвари, FSM в NATS KV |
| `img-converter/` | воркер на FastStream: берёт задачи из NATS JetStream, рисует водяной знак (Pillow) |
| `nats/` | конфиг NATS и одноразовая миграция: KV-бакеты, хранилище объектов, стрим `WATERMARK` |
| `database/` | модели SQLAlchemy, репозиторий и миграции Alembic |
| `I18N/` | переводы на Fluent (fluentogram), русский и английский |
| `logs/` | настройка structlog: цветной вывод для разработки, JSON для продакшена |
| `config.py`, `settings.toml` | настройки через Dynaconf, проверка через Pydantic |
| `compose.yaml` | все сервисы вместе: бот, воркер, NATS, PostgreSQL и обе миграции |

Как идёт одна задача:

1. Пользователь присылает текст, потом фото.
2. Бот кладёт фото в хранилище объектов NATS и публикует задачу в `watermark.tasks`.
3. Воркер забирает задачу, рисует водяной знак, кладёт результат в хранилище и публикует отчёт в `watermark.done`.
4. Бот получает отчёт и отправляет пользователю готовое фото.

## Запуск в Docker

Нужен Docker с плагином Compose. Проверено на Python 3.13, aiogram 3.34, aiogram-dialog 2.6,
FastStream 0.7, NATS 2.15 и PostgreSQL 18.

```bash
cp secrets.toml.example .secrets.toml   # впишите токен бота от @BotFather
docker compose --profile all up --build
```

Compose сначала дождётся готовности NATS и PostgreSQL, прогонит обе миграции
(`nats-migrate` и `db-migrate`) и только потом запустит воркер и бота.
Команды бота (только в личных сообщениях):

- `/start` — начать: бот попросит текст водяного знака, потом фото;
- `/get_info` — с какого дня вы пользуетесь ботом.

Профили `compose.yaml`:

- `all` — всё;
- `without_bot` — всё, кроме бота (бота можно запускать из IDE);
- `infrastructure` — только NATS и PostgreSQL с миграциями.

## Запуск бота из IDE

```bash
docker compose --profile without_bot up --build -d
uv sync
APP_CONF_DB__HOST=127.0.0.1:5432 APP_CONF_NATS__ADDRESS=nats://127.0.0.1:4222 uv run python app.py
```

Любую настройку из `settings.toml` можно переопределить переменной окружения
с префиксом `APP_CONF_`: двойное подчёркивание означает вложенность (`APP_CONF_DB__HOST` → `db.host`).
Окружение выбирается переменной `APP_ENV`: по умолчанию `development`, а `production` включает JSON-логи.

## Тесты

Юнит-тестам ничего не нужно:

```bash
uv run pytest
cd img-converter && uv run pytest
```

Интеграционные тесты идут против настоящих NATS и PostgreSQL. Поднимите инфраструктуру
с миграциями и передайте адреса переменными:

```bash
docker compose --profile infrastructure up --build -d
APP_CONF_DB__HOST=127.0.0.1:5432 APP_CONF_DB__USERNAME=username APP_CONF_DB__PASSWORD=password \
APP_CONF_BOT__TOKEN=42:TEST APP_CONF_NATS__ADDRESS=nats://127.0.0.1:4222 uv run pytest
cd img-converter && NATS_URL=nats://127.0.0.1:4222 uv run pytest
```

Без этих переменных интеграционные тесты пропускаются (`skipped`).

## Если что-то не работает

Опишите проблему в issues этого репозитория или в [чате курса](https://t.me/aiogram_stepik_course).
