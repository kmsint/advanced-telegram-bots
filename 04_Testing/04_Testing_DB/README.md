# Тестирование взаимодействия с СУБД

В этом каталоге расположены исходники к теме "Тестирование взаимодействия с СУБД" модуля "Тестирование".

## Запуск тестов

Тестам нужна живая PostgreSQL. Поднимите её из `docker-compose.yml`, создайте файл настроек
по образцу `settings.example.yml` и передайте путь к нему в переменной окружения `BOT_CONFIG_FILE`:

```bash
docker compose up -d
cp settings.example.yml settings.yml
uv sync
BOT_CONFIG_FILE=settings.yml uv run pytest tests
```

Приобрести курс можно на [платформе Stepik](https://stepik.org/a/153850?utm_source=course-github&utm_medium=readme&utm_campaign=testing-db).
