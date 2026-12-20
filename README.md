# Telegram-боты на Python: продвинутый уровень

В этом репозитории расположены исходные тексты к различным модулям курса
"[Telegram-боты на Python: продвинутый уровень](https://stepik.org/a/153850?utm_source=course-github&utm_medium=readme&utm_campaign=repo-root)".
Названия каталогов соответствуют номеру модуля в оглавлении.

Репозиторий — форк [MasterGroosha/advanced-telegram-bots](https://github.com/MasterGroosha/advanced-telegram-bots):
исходники к модулям написал Groosha, здесь они обновляются под актуальные версии библиотек.

## Версии

Каталоги с файлом `pyproject.toml` обновлены и проверены на Python 3.13, aiogram 3.34, SQLAlchemy 2.1, pytest 9.
Каждый такой каталог — отдельный проект [uv](https://docs.astral.sh/uv/): точные версии
зависимостей лежат в его `uv.lock`. Чтобы установить их и запустить тесты, перейдите в каталог примера и выполните:

```bash
uv sync
uv run pytest tests
```

Шаблон из модуля 10 (`10_Template`) состоит из нескольких сервисов и запускается через Docker Compose,
как это сделать — в его [README](10_Template/README.md).

Если вы нашли какую-либо ошибку в исходниках, пожалуйста, воспользуйтесь секцией **issues** над списком файлов.
Комментарии о текстовой (описательной) части можно оставлять прямо на Степике под каждым из шагов любого модуля.

Приобрести курс можно на [платформе Stepik](https://stepik.org/a/153850?utm_source=course-github&utm_medium=readme&utm_campaign=repo-root).
