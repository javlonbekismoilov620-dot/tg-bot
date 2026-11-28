from __future__ import annotations

from collections.abc import AsyncIterator

import httpx
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.api.app import create_app
from marifa.config import Settings
from marifa.db.models import User
from tests.test_telegram_auth import make_init_data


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


def auth(user_id: int = 777) -> dict[str, str]:
    return {"Authorization": f"tma {make_init_data(user_id)}"}


async def test_health(client: httpx.AsyncClient) -> None:
    assert (await client.get("/health")).json() == {"status": "ok", "database": None}
    ready = await client.get("/health/ready")
    assert ready.status_code == 200 and ready.json()["database"] == "ok"
    assert ready.headers["x-content-type-options"] == "nosniff"


async def test_me_requires_valid_init_data(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/me")).status_code == 401
    bad_scheme = await client.get("/api/v1/me", headers={"Authorization": "Bearer abc"})
    assert bad_scheme.status_code == 401
    forged = make_init_data(777).replace("777", "1")
    response = await client.get("/api/v1/me", headers={"Authorization": f"tma {forged}"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "tma"


async def test_me_returns_profile_and_registers_user(
    client: httpx.AsyncClient, session: AsyncSession
) -> None:
    response = await client.get("/api/v1/me", headers=auth(777))
    assert response.status_code == 200
    body = response.json()
    assert body["telegram_id"] == 777
    assert body["name"] == "Javlonbek"
    assert body["is_onboarded"] is False
    assert body["level"]["number"] == 1
    assert body["goal"] is None
    user = (await session.execute(select(User).where(User.telegram_id == 777))).scalar_one()
    assert user.username == "javlon"


async def test_blocked_user_gets_403(client: httpx.AsyncClient, session: AsyncSession) -> None:
    await client.get("/api/v1/me", headers=auth(778))
    user = (await session.execute(select(User).where(User.telegram_id == 778))).scalar_one()
    user.is_blocked = True
    await session.commit()
    assert (await client.get("/api/v1/me", headers=auth(778))).status_code == 403


async def test_categories(client: httpx.AsyncClient) -> None:
    body = (await client.get("/api/v1/categories")).json()
    assert len(body) == 11
    assert body[0] == {"id": 1, "slug": "badiiy-adabiyot", "name": "Badiiy adabiyot", "emoji": "📖"}


async def test_admin_endpoint_is_rbac_protected(client: httpx.AsyncClient) -> None:
    # Rad etilgan so‘rov tranzaksiyasi bekor qilinadi — u bazada hech narsa qoldirmaydi.
    assert (await client.get("/api/v1/admin/stats", headers=auth(777))).status_code == 403
    assert (await client.get("/api/v1/me", headers=auth(777))).status_code == 200
    response = await client.get("/api/v1/admin/stats", headers=auth(900_001))
    assert response.status_code == 200
    assert response.json()["total_users"] == 2
