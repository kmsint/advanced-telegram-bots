# Build stage: uv installs the locked dependencies into /app/.venv
FROM ghcr.io/astral-sh/uv:0.14-python3.13-trixie-slim AS build

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 UV_PYTHON_DOWNLOADS=0

# Dependencies first: this layer is rebuilt only when pyproject.toml or uv.lock change
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-install-project

# Run stage: the same Python without uv, the virtual environment and the code
FROM python:3.13-slim-trixie

WORKDIR /app
RUN useradd --create-home --uid 10001 bot
COPY --from=build /app/.venv /app/.venv
COPY . .
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1

USER bot
CMD ["python", "app.py"]
