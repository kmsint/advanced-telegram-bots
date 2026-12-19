# Деплой

Исходники к разделу «Деплой»: бот, который считает нажатия `/start` и хранит счётчик в FSM.
Без `REDIS_DSN` счётчик живёт в памяти, с ним — в Redis.

Локально:

```bash
uv sync
BOT_TOKEN=... uv run python -m bot
uv run pytest tests
```

systemd: файлы в каталоге `systemd/`, токен — в `/etc/mysuperbot.env` с правами `600`
(образец — `systemd/mysuperbot.env.example`).

Docker Compose:

```bash
cp .env.example .env   # и впишите свой токен
docker compose up --build
```

Приобрести курс можно на [платформе Stepik](https://stepik.org/a/153850?utm_source=course-github&utm_medium=readme&utm_campaign=deploy).
