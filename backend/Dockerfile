# syntax=docker/dockerfile:1.7
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv

WORKDIR /app

# Avval faqat bog‘liqliklar — kod o‘zgarganda bu qatlam keshdan olinadi.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY migrations ./migrations
COPY src ./src
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

# Root huquqisiz ishlash
RUN useradd --create-home --uid 10001 marifa
USER marifa

# Standart: bot. API uchun: `python -m marifa.api`, migratsiya: `alembic upgrade head`.
CMD ["python", "-m", "marifa.bot"]
