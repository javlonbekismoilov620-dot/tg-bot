"""Admin panel API: RBAC, katalog, foydalanuvchilar, tangalar, moderatsiya, ommaviy xabarlar,
viktorina, hamjamiyat, audit; API so‘rovlar chegarasi va Sentry tozalagichi."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from marifa.api.app import create_app
from marifa.bot.scheduler import send_broadcast_batch
from marifa.config import Settings
from marifa.db.base import Base
from marifa.db.models import AuditLog, Broadcast, Category, User
from marifa.infra.observability import scrub
from tests.telegram_harness import BotHarness
from tests.test_api import auth

SUPER = 900_001  # conftest: ADMIN_IDS

#: Admin testlari sessiya davomida bir marta yuklanadigan katalogni o‘zgartiradi — har testdan
#: keyin yangi qo‘shilgan yozuvlar o‘chiriladi (tartib: FK RESTRICT sabab avval kitoblar).
CATALOG_TABLES = ("books", "authors", "categories", "tags", "quiz_questions", "clubs", "marathons")


@pytest_asyncio.fixture(loop_scope="session", autouse=True)
async def _restore_catalog(engine: AsyncEngine) -> AsyncIterator[None]:
    tables = [Base.metadata.tables[name] for name in CATALOG_TABLES]
    async with engine.connect() as conn:
        marks = [
            int((await conn.execute(select(func.coalesce(func.max(t.c.id), 0)))).scalar_one())
            for t in tables
        ]
    yield
    async with engine.begin() as conn:
        for table, mark in zip(tables, marks, strict=True):
            await conn.execute(delete(table).where(table.c.id > mark))


async def make_user(client: httpx.AsyncClient, telegram_id: int) -> int:
    response = await client.get("/api/v1/me", headers=auth(telegram_id))
    assert response.status_code == 200
    return int(response.json()["id"])


async def onboard_in_db(sessionmaker: async_sessionmaker[AsyncSession], *telegram_ids: int) -> None:
    async with sessionmaker() as session:
        for telegram_id in telegram_ids:
            user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
            assert user is not None
            user.onboarded_at = datetime.now(UTC)
        await session.commit()


async def grant(client: httpx.AsyncClient, telegram_id: int, role: str) -> int:
    user_id = await make_user(client, telegram_id)
    response = await client.put(
        f"/api/v1/admin/users/{user_id}/role", json={"role": role}, headers=auth(SUPER)
    )
    assert response.status_code == 200, response.text
    return user_id


async def ids(client: httpx.AsyncClient) -> tuple[int, int]:
    authors = (await client.get("/api/v1/admin/authors?q=qodiriy", headers=auth(SUPER))).json()
    categories = (await client.get("/api/v1/admin/categories", headers=auth(SUPER))).json()
    return authors[0]["id"], categories[0]["id"]


def book_form(author_id: int, category_id: int, **extra: object) -> dict[str, object]:
    return {
        "title": "Sinov kitobi",
        "author_ids": [author_id],
        "category_ids": [category_id],
        "description": "Admin paneldan qo‘shilgan kitob.",
        "language": "uz",
        "publication_year": 2020,
        "page_count": 240,
        "tags": ["Sinov", "sinov", "yangi teg"],
        "sources": [{"kind": "buy", "label": "Nashriyot sayti", "url": "https://example.uz/kitob"}],
        **extra,
    }


# ───────────────────────────── RBAC ─────────────────────────────


async def test_rbac(client: httpx.AsyncClient) -> None:
    await make_user(client, 5001)
    assert (await client.get("/api/v1/admin/books")).status_code == 401
    assert (await client.get("/api/v1/admin/books", headers=auth(5001))).status_code == 403
    assert (await client.get("/api/v1/admin/reports", headers=auth(5001))).status_code == 403

    await grant(client, 5002, "moderator")
    assert (await client.get("/api/v1/admin/reports", headers=auth(5002))).status_code == 200
    assert (await client.get("/api/v1/admin/books", headers=auth(5002))).status_code == 403

    await grant(client, 5003, "admin")
    assert (await client.get("/api/v1/admin/books", headers=auth(5003))).status_code == 200
    stats = (await client.get("/api/v1/admin/stats", headers=auth(5003))).json()
    assert stats["books"] >= 49 and "open_reports" in stats


async def test_roles_only_by_superadmin(client: httpx.AsyncClient) -> None:
    await grant(client, 5010, "admin")
    target = await make_user(client, 5011)
    denied = await client.put(
        f"/api/v1/admin/users/{target}/role", json={"role": "moderator"}, headers=auth(5010)
    )
    assert denied.status_code == 403
    superadmin = await make_user(client, SUPER)
    self_change = await client.put(
        f"/api/v1/admin/users/{superadmin}/role", json={"role": "user"}, headers=auth(SUPER)
    )
    assert self_change.status_code == 403
    bad = await client.put(
        f"/api/v1/admin/users/{target}/role", json={"role": "superadmin"}, headers=auth(SUPER)
    )
    assert bad.status_code == 422


# ───────────────────────────── Katalog ─────────────────────────────


async def test_book_crud_and_validation(client: httpx.AsyncClient) -> None:
    author_id, category_id = await ids(client)
    url = "/api/v1/admin/books"
    headers = auth(SUPER)

    for bad in (
        {"cover_url": "http://example.uz/c.jpg"},
        {"isbn": "978-5-00000-000-1"},
        {"language": "xx"},
        {"author_ids": [999_999]},
        {
            "sources": [
                {"kind": "licensed_file", "label": "Fayl", "url": "https://example.uz/f.pdf"}
            ]
        },
    ):
        response = await client.post(
            url, json=book_form(author_id, category_id, **bad), headers=headers
        )
        assert response.status_code == 422, bad

    created = await client.post(
        url, json=book_form(author_id, category_id, isbn="978-0-306-40615-7"), headers=headers
    )
    assert created.status_code == 201, created.text
    book = created.json()
    assert book["slug"] == "sinov-kitobi" and book["isbn"] == "9780306406157"
    assert book["tags"] == ["sinov", "yangi teg"]  # takrorlar birlashtirildi
    found = (await client.get("/api/v1/books?q=sinov kitobi")).json()
    assert [item["id"] for item in found["items"]] == [book["id"]]

    clash = await client.post(
        url, json=book_form(author_id, category_id, isbn="9780306406157"), headers=headers
    )
    assert clash.status_code == 422

    second = await client.post(url, json=book_form(author_id, category_id), headers=headers)
    assert second.json()["slug"] == "sinov-kitobi-2"

    hidden = book_form(author_id, category_id, title="Yangi nom", is_published=False)
    updated = await client.put(f"{url}/{book['id']}", json=hidden, headers=headers)
    assert updated.status_code == 200 and updated.json()["title"] == "Yangi nom"
    assert (await client.get(f"/api/v1/books/{book['id']}")).status_code == 404  # nashrdan olindi
    listed = (await client.get(f"{url}?q=yangi nom", headers=headers)).json()
    assert listed["items"][0]["is_published"] is False

    audit = (await client.get("/api/v1/admin/audit", headers=headers)).json()
    actions = [row["action"] for row in audit["items"]]
    assert "book.created" in actions and "book.updated" in actions
    assert audit["items"][0]["actor"]


async def test_authors_and_categories(client: httpx.AsyncClient, session: AsyncSession) -> None:
    headers = auth(SUPER)
    author = await client.post(
        "/api/v1/admin/authors",
        json={"name": "Sinov Muallif", "years": "1950–2020"},
        headers=headers,
    )
    assert author.status_code == 201
    found = (await client.get("/api/v1/admin/authors?q=sinov", headers=headers)).json()
    assert found[0]["name"] == "Sinov Muallif"

    created = await client.post(
        "/api/v1/admin/categories", json={"name": "Sinov janri", "emoji": "🧪"}, headers=headers
    )
    assert created.status_code == 201
    category_id = created.json()["id"]
    off = await client.put(
        f"/api/v1/admin/categories/{category_id}",
        json={"name": "Sinov janri", "emoji": "🧪", "is_active": False},
        headers=headers,
    )
    assert off.json()["is_active"] is False
    public = (await client.get("/api/v1/categories")).json()
    assert category_id not in {c["id"] for c in public}
    category = await session.get(Category, category_id)
    assert category is not None and category.slug == "sinov-janri"


# ───────────────────────────── Foydalanuvchilar va tangalar ─────────────────────────────


async def test_block_unblock_and_hierarchy(client: httpx.AsyncClient) -> None:
    target = await make_user(client, 5020)
    admin_id = await grant(client, 5021, "admin")
    found = (await client.get("/api/v1/admin/users?q=5020", headers=auth(SUPER))).json()
    assert [u["id"] for u in found["items"]] == [target]

    no_reason = await client.post(
        f"/api/v1/admin/users/{target}/block", json={"reason": ""}, headers=auth(5021)
    )
    assert no_reason.status_code == 422
    blocked = await client.post(
        f"/api/v1/admin/users/{target}/block", json={"reason": "spam"}, headers=auth(5021)
    )
    assert blocked.status_code == 200 and blocked.json()["is_blocked"] is True
    assert (await client.get("/api/v1/me", headers=auth(5020))).status_code == 403

    unblocked = await client.post(f"/api/v1/admin/users/{target}/unblock", headers=auth(5021))
    assert unblocked.json()["is_blocked"] is False
    assert [h["action"] for h in unblocked.json()["history"]][:2] == [
        "user.unblocked",
        "user.blocked",
    ]

    superadmin = await make_user(client, SUPER)
    up = await client.post(
        f"/api/v1/admin/users/{superadmin}/block", json={"reason": "test"}, headers=auth(5021)
    )
    assert up.status_code == 403
    me = await client.post(
        f"/api/v1/admin/users/{admin_id}/block", json={"reason": "test"}, headers=auth(5021)
    )
    assert me.status_code == 403


async def test_coin_adjustment_is_idempotent(client: httpx.AsyncClient) -> None:
    target = await make_user(client, 5030)
    url = f"/api/v1/admin/users/{target}/coins"
    body = {"amount": 100, "note": "Tanlov g‘olibi"}
    assert (await client.post(url, json=body, headers=auth(SUPER))).status_code == 422  # kalitsiz

    headers = {**auth(SUPER), "Idempotency-Key": "req-12345678"}
    first = await client.post(url, json=body, headers=headers)
    again = await client.post(url, json=body, headers=headers)
    assert first.status_code == again.status_code == 200
    assert again.json()["coin_balance"] == first.json()["coin_balance"] == 100

    too_much = await client.post(
        url,
        json={"amount": -500, "note": "xato"},
        headers={**auth(SUPER), "Idempotency-Key": "req-87654321"},
    )
    assert too_much.status_code == 422
    over_limit = await client.post(
        url,
        json={"amount": 20_000, "note": "xato"},
        headers={**auth(SUPER), "Idempotency-Key": "req-00000001"},
    )
    assert over_limit.status_code == 422
    detail = (await client.get(f"/api/v1/admin/users/{target}", headers=auth(SUPER))).json()
    assert detail["transactions"][0]["amount"] == 100
    assert detail["history"][0]["action"] == "coins.adjusted"


# ───────────────────────────── Moderatsiya ─────────────────────────────

GOOD_REVIEW = (
    "Juda ta’sirli asar: qahramonlar taqdiri, tarixiy muhit va til boyligi meni hayratda qoldirdi."
)


async def test_reports_moderation(client: httpx.AsyncClient) -> None:
    await make_user(client, 5040)
    books = (await client.get("/api/v1/books?q=sarob")).json()
    book_id = books["items"][0]["id"]
    await client.put(f"/api/v1/shelf/{book_id}", json={"status": "reading"}, headers=auth(5040))
    written = await client.post(
        f"/api/v1/books/{book_id}/reviews", json={"text": GOOD_REVIEW}, headers=auth(5040)
    )
    assert written.status_code in (200, 201), written.text
    reviews = (await client.get(f"/api/v1/books/{book_id}/reviews", headers=auth(5041))).json()
    review_id = reviews["items"][0]["id"]
    await client.post(
        f"/api/v1/reviews/{review_id}/report", json={"reason": "spoiler"}, headers=auth(5041)
    )

    await grant(client, 5042, "moderator")
    queue = (await client.get("/api/v1/admin/reports", headers=auth(5042))).json()
    assert queue["open_total"] == 1 and queue["items"][0]["reasons"] == ["spoiler"]
    decided = await client.post(
        f"/api/v1/admin/reports/{review_id}", json={"decision": "hide"}, headers=auth(5042)
    )
    assert decided.status_code == 204
    assert (await client.get("/api/v1/admin/reports", headers=auth(5042))).json()["open_total"] == 0
    after = (await client.get(f"/api/v1/books/{book_id}/reviews", headers=auth(5041))).json()
    assert after["total"] == 0


# ───────────────────────────── Ommaviy xabarlar ─────────────────────────────


async def test_broadcast_lifecycle(
    client: httpx.AsyncClient,
    harness: BotHarness,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    for telegram_id in (5050, 5051, 5052):
        await make_user(client, telegram_id)
    await make_user(client, 5053)  # ro‘yxatdan o‘tmagan — xabar olmaydi
    await onboard_in_db(sessionmaker, 5050, 5051, 5052)
    harness.fake.blocked.add(5052)

    url = "/api/v1/admin/broadcasts"
    assert (await client.get(url, headers=auth(SUPER))).json()["audience"] == 3
    created = await client.post(
        url, json={"text": "Yangi kitoblar qo‘shildi! <b>xush kelibsiz</b>"}, headers=auth(SUPER)
    )
    assert created.status_code == 201 and created.json()["total"] == 3
    busy = await client.post(url, json={"text": "Ikkinchi"}, headers=auth(SUPER))
    assert busy.status_code == 409

    assert await send_broadcast_batch(harness.bot, sessionmaker, batch=2) is True
    assert await send_broadcast_batch(harness.bot, sessionmaker, batch=2) is True
    assert await send_broadcast_batch(harness.bot, sessionmaker, batch=2) is True  # yakunlash
    assert await send_broadcast_batch(harness.bot, sessionmaker, batch=2) is False

    item = (await client.get(url, headers=auth(SUPER))).json()["items"][0]
    assert item["status"] == "done" and item["sent"] == 2 and item["failed"] == 1
    attempts = [m for m in harness.fake.requests if type(m).__name__ == "SendMessage"]
    assert sorted(int(m.chat_id) for m in attempts) == [5050, 5051, 5052]  # har biriga bir marta
    assert all(m.parse_mode is None for m in attempts)  # HTML talqin qilinmaydi
    assert harness.fake.chat(5050).order and harness.fake.chat(5051).order
    assert not harness.fake.chat(5052).order  # botni bloklagan
    async with sessionmaker() as session:
        blocked = await session.scalar(select(User).where(User.telegram_id == 5052))
        assert blocked is not None and blocked.bot_blocked_at is not None
        actions = (await session.execute(select(AuditLog.action))).scalars().all()
        assert "broadcast.created" in actions and "broadcast.sent" in actions


async def test_broadcast_cancel(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    created = await client.post(
        "/api/v1/admin/broadcasts", json={"text": "Bekor qilinadi"}, headers=auth(SUPER)
    )
    broadcast_id = created.json()["id"]
    cancelled = await client.post(
        f"/api/v1/admin/broadcasts/{broadcast_id}/cancel", headers=auth(SUPER)
    )
    assert cancelled.json()["status"] == "cancelled"
    async with sessionmaker() as session:
        broadcast = await session.get(Broadcast, broadcast_id)
        assert broadcast is not None and broadcast.finished_at is not None


# ───────────────────────────── Viktorina va hamjamiyat ─────────────────────────────


async def test_quiz_clubs_marathons(client: httpx.AsyncClient) -> None:
    headers = auth(SUPER)
    question = {
        "topic": "authors",
        "question": "«Sarob» romanining muallifi kim?",
        "options": ["Abdulla Qahhor", "Oybek", "Cho‘lpon", "G‘afur G‘ulom"],
        "correct_index": 0,
        "explanation": "«Sarob» — Abdulla Qahhorning romani.",
    }
    duplicate = {**question, "options": ["A", "a", "B", "C"]}
    assert (
        await client.post("/api/v1/admin/quiz", json=duplicate, headers=headers)
    ).status_code == 422
    created = await client.post("/api/v1/admin/quiz", json=question, headers=headers)
    assert created.status_code == 201
    toggled = await client.patch(
        f"/api/v1/admin/quiz/{created.json()['id']}", json={"is_active": False}, headers=headers
    )
    assert toggled.json()["is_active"] is False

    club = await client.post(
        "/api/v1/admin/clubs",
        json={"name": "Klassika klubi", "telegram_url": "https://t.me/klassika_klubi"},
        headers=headers,
    )
    assert club.status_code == 201
    bad_club = await client.post(
        "/api/v1/admin/clubs",
        json={"name": "Yomon", "telegram_url": "https://evil.example/x"},
        headers=headers,
    )
    assert bad_club.status_code == 422
    clubs = (await client.get("/api/v1/clubs", headers=headers)).json()
    assert "Klassika klubi" in {c["name"] for c in clubs}

    today = date.today()
    marathon = {
        "title": "Qishki marafon", "unit": "pages", "target": 500,
        "starts_on": today.isoformat(), "ends_on": (today + timedelta(days=30)).isoformat(),
        "reward_coins": 100,
    }  # fmt: skip
    assert (
        await client.post("/api/v1/admin/marathons", json=marathon, headers=headers)
    ).status_code == 201
    backwards = {**marathon, "ends_on": (today - timedelta(days=1)).isoformat()}
    assert (
        await client.post("/api/v1/admin/marathons", json=backwards, headers=headers)
    ).status_code == 422
    greedy = {**marathon, "reward_coins": 5000}
    assert (
        await client.post("/api/v1/admin/marathons", json=greedy, headers=headers)
    ).status_code == 422


# ───────────────────────────── Xavfsizlik ─────────────────────────────


@pytest_asyncio.fixture(loop_scope="session")
async def limited_client(
    settings: Settings, sessionmaker: async_sessionmaker[AsyncSession]
) -> AsyncIterator[httpx.AsyncClient]:
    limited = settings.model_copy(update={"api_rate_limit_requests": 3})
    app = create_app(limited)
    app.state.settings = limited
    app.state.sessionmaker = sessionmaker
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


async def test_api_rate_limit(limited_client: httpx.AsyncClient) -> None:
    statuses = [
        (await limited_client.get("/api/v1/me", headers=auth(5060))).status_code for _ in range(4)
    ]
    assert statuses == [200, 200, 200, 429]
    other = await limited_client.get("/api/v1/me", headers=auth(5061))
    assert other.status_code == 200  # chegara foydalanuvchi bo‘yicha
    limited = await limited_client.get("/api/v1/me", headers=auth(5060))
    assert limited.headers["retry-after"] == "60"


def test_sentry_scrubber_removes_private_data() -> None:
    event = {
        "request": {
            "url": "https://x/api",
            "headers": {"Authorization": "tma secret"},
            "data": "{}",
            "cookies": {},
        },
        "user": {"id": 1},
        "message": "boom",
    }
    cleaned = scrub(event)
    assert cleaned["request"] == {"url": "https://x/api"}
    assert "user" not in cleaned and cleaned["message"] == "boom"


@pytest.mark.parametrize("dsn", ["", None])
def test_sentry_disabled_without_dsn(settings: Settings, dsn: str | None) -> None:
    from marifa.infra.observability import init_sentry

    assert init_sentry(settings.model_copy(update={"sentry_dsn": dsn or None}), "test") is False


FAKE_TOKEN = "123456789:" + "A" * 35  # soxta, token ko‘rinishidagi qiymat


def test_bot_token_is_redacted_from_sentry_events() -> None:
    event = {
        "exception": {
            "values": [
                {"value": f"Cannot connect to https://api.telegram.org/bot{FAKE_TOKEN}/getMe"}
            ]
        },
        "breadcrumbs": {
            "values": [{"data": {"url": f"https://api.telegram.org/bot{FAKE_TOKEN}/sendMessage"}}]
        },
    }
    cleaned = scrub(event)
    assert FAKE_TOKEN not in str(cleaned)
    assert "[REDACTED]" in cleaned["exception"]["values"][0]["value"]


def test_bot_token_is_redacted_from_logs(capsys: pytest.CaptureFixture[str]) -> None:
    import logging

    from marifa.logging import get_logger, setup_logging

    setup_logging("INFO", json=True)
    get_logger("test").warning(
        "telegram_error", url=f"https://api.telegram.org/bot{FAKE_TOKEN}/getMe"
    )
    try:
        raise RuntimeError(f"request failed: /bot{FAKE_TOKEN}/getUpdates")
    except RuntimeError:
        logging.getLogger("aiogram").exception("polling failed")
    output = capsys.readouterr().err
    assert "telegram_error" in output and "polling failed" in output
    assert FAKE_TOKEN not in output and "[REDACTED]" in output
