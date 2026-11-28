# syntax=docker/dockerfile:1.7
# Build konteksti — repozitoriy ildizi (docker-compose.yml: context: .).

# ── 1. Telegram Mini App (React + Vite) ──
FROM node:22.11.0-alpine AS miniapp
WORKDIR /miniapp
COPY miniapp/package.json miniapp/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY miniapp/ ./
RUN npm run build

# ── 2. Python backend (bot + API) ──
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv

WORKDIR /app

# Avval faqat bog‘liqliklar — kod o‘zgarganda bu qatlam keshdan olinadi.
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/src ./src
RUN uv sync --frozen --no-dev

# Yig‘ilgan Mini App — API uni `/app/` ostida beradi.
COPY --from=miniapp /miniapp/dist ./miniapp
ENV PATH="/app/.venv/bin:$PATH" \
    MINIAPP_DIR=/app/miniapp

# Root huquqisiz ishlash
RUN useradd --create-home --uid 10001 marifa
USER marifa

# Standart: bot. API uchun: `python -m marifa.api`, migratsiya: `alembic upgrade head`.
CMD ["python", "-m", "marifa.bot"]
