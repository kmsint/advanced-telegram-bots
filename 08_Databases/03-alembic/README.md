# Alembic

В этом каталоге расположены исходники к теме "Alembic" модуля "Работа с СУБД".

Все три подкаталога используют общий проект uv из этого каталога: зависимости ставятся один раз,
а команды запускаются из нужного подкаталога.

```bash
uv sync
cd first_migration
BOT_CONFIG=config.yml uv run alembic upgrade head
BOT_CONFIG=config.yml uv run python -m bot
```

Приобрести курс можно на [платформе Stepik](https://stepik.org/a/153850?utm_source=course-github&utm_medium=readme&utm_campaign=alembic).
