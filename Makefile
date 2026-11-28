.PHONY: install lint format test migrate seed import revision bot api up down logs

BACKEND := cd backend &&

install:  ## Bog‘liqliklarni o‘rnatish
	$(BACKEND) uv sync

lint:  ## Kod sifati tekshiruvi
	$(BACKEND) uv run ruff check src tests migrations
	$(BACKEND) uv run ruff format --check src tests migrations

format:  ## Kodni formatlash
	$(BACKEND) uv run ruff format src tests migrations
	$(BACKEND) uv run ruff check --fix src tests migrations

test:  ## Testlar (PostgreSQL kerak: TEST_DATABASE_URL)
	$(BACKEND) uv run pytest

migrate:  ## Migratsiyalarni qo‘llash
	$(BACKEND) uv run alembic upgrade head

seed:  ## Boshlang‘ich katalog va viktorina savollarini yuklash (faqat yangi yozuvlar)
	$(BACKEND) uv run python -m marifa.cli import-catalog
	$(BACKEND) uv run python -m marifa.cli import-quiz

import:  ## O‘z katalogingizni yuklash: make import f=../katalog.json [u=1 — mavjudlarini yangilash]
	$(BACKEND) uv run python -m marifa.cli import-catalog $(f) $(if $(u),--update,)

revision:  ## Yangi migratsiya: make revision m="tavsif"
	$(BACKEND) uv run alembic revision --autogenerate -m "$(m)"

bot:  ## Botni lokal ishga tushirish (polling)
	$(BACKEND) uv run python -m marifa.bot

api:  ## API’ni lokal ishga tushirish
	$(BACKEND) uv run python -m marifa.api

up:  ## Docker’da hammasini ishga tushirish
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f bot api
