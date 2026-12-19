# Файл имеет название Dockerfile
# Без расширений и с большой буквы

FROM python:3.13-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.14 /uv /bin/uv
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH"
COPY bot /app/bot
CMD ["python", "-m", "bot"]
