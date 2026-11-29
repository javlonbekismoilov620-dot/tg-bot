"""Test infratuzilmasi.

* Haqiqiy PostgreSQL ishlatiladi (`TEST_DATABASE_URL`, standart: lokal `marifa_test`).
  Sxema Alembic migratsiyalari orqali yaratiladi — migratsiyalar ham shu yo‘l bilan sinovdan o‘tadi.
* Har bir testdan keyin foydalanuvchi ma’lumotlari tozalanadi (janrlar seed sifatida qoladi).
"""

from __future__ import annotations

import json
import os

os.environ.update(
    {
        "ENVIRONMENT": "test",
        "BOT_TOKEN": "123456:TEST-TOKEN-for-marifa-tests",
        "SECRET_KEY": "test-secret-key-0123456789abcdef0123456789",
        "DATABASE_URL": os.environ.get(
            "TEST_DATABASE_URL", "postgresql+asyncpg://marifa:marifa@localhost:5432/marifa_test"
        ),
        "ADMIN_IDS": "900001",
        "RATE_LIMIT_EVENTS": "100000",
        "LOG_LEVEL": "WARNING",
    }
)
os.environ.pop("REDIS_URL", None)

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from marifa.cli import DEFAULT_CATALOG, DEFAULT_QUIZ
from marifa.config import Settings, get_settings
from marifa.db.session import create_engine, create_sessionmaker
from marifa.services import quiz
from marifa.services.catalog_import import import_catalog, load_catalog_file

# Testlar dasturchining `.env` faylidan (haqiqiy token, Redis va h.k.) butunlay ajratilgan.
Settings.model_config["env_file"] = None
get_settings.cache_clear()

BACKEND_DIR = Path(__file__).resolve().parents[1]
USER_TABLES = ("users", "audit_logs", "account_tombstones")


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


def _alembic_config(connection) -> Config:  # type: ignore[no-untyped-def]
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.attributes["connection"] = connection
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine(settings: Settings) -> AsyncIterator[AsyncEngine]:
    engine = create_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync_conn: command.upgrade(_alembic_config(sync_conn), "head"))
    # Boshlang‘ich katalog — botdagi kutubxona va qidiruv real ma’lumot bilan sinaladi.
    async with create_sessionmaker(engine)() as session:
        await import_catalog(session, load_catalog_file(DEFAULT_CATALOG))
        await quiz.import_questions(session, json.loads(DEFAULT_QUIZ.read_text(encoding="utf-8")))
        await session.commit()
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
def sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return create_sessionmaker(engine)


@pytest_asyncio.fixture(loop_scope="session", autouse=True)
async def _clean_database(request: pytest.FixtureRequest) -> AsyncIterator[None]:
    yield
    if "engine" not in request.fixturenames:
        return
    engine: AsyncEngine = request.getfixturevalue("engine")
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {', '.join(USER_TABLES)} RESTART IDENTITY CASCADE"))


@pytest_asyncio.fixture(loop_scope="session")
async def session(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as session:
        yield session


# ───────────────────────────── Bot harness ─────────────────────────────

from aiogram import Bot, Dispatcher  # noqa: E402
from aiogram.client.default import DefaultBotProperties  # noqa: E402
from aiogram.enums import ParseMode  # noqa: E402
from aiogram.fsm.storage.memory import MemoryStorage  # noqa: E402

from marifa.bot.app import build_dispatcher  # noqa: E402
from marifa.infra.ratelimit import MemoryRateLimiter  # noqa: E402
from tests.telegram_harness import BotHarness, FakeTelegramSession  # noqa: E402


@pytest.fixture(scope="session")
def _dispatcher(
    settings: Settings, sessionmaker: async_sessionmaker[AsyncSession]
) -> tuple[Dispatcher, MemoryStorage]:
    storage = MemoryStorage()
    dp = build_dispatcher(
        settings=settings,
        sessionmaker=sessionmaker,
        storage=storage,
        rate_limiter=MemoryRateLimiter(settings.rate_limit_events, 60),
    )
    return dp, storage


@pytest.fixture
def harness(_dispatcher: tuple[Dispatcher, MemoryStorage], settings: Settings) -> BotHarness:
    dp, storage = _dispatcher
    storage.storage.clear()
    fake = FakeTelegramSession()
    bot = Bot(
        token=settings.bot_token.get_secret_value(),
        session=fake,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    return BotHarness(dp, bot, fake)


# ───────────────────────────── API klienti ─────────────────────────────

import httpx  # noqa: E402
from fastapi import FastAPI  # noqa: E402

from marifa.api.app import create_app  # noqa: E402


@pytest_asyncio.fixture(loop_scope="session")
async def client(
    settings: Settings, sessionmaker: async_sessionmaker[AsyncSession]
) -> AsyncIterator[httpx.AsyncClient]:
    app: FastAPI = create_app(settings)
    # lifespan o‘rniga test DB’siga ulangan holatni beramiz
    app.state.settings = settings
    app.state.sessionmaker = sessionmaker
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
