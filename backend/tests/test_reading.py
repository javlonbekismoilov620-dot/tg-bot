"""Sprint 3: javon, o‘qish jurnali, statistika va maqsad progressi."""

from __future__ import annotations

from datetime import date, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts
from marifa.core.enums import GoalPeriod, GoalUnit
from marifa.core.goals import GoalSpec
from marifa.db.models import Book, ReadingLog, ShelfEntry, ShelfStatus, User
from marifa.services import catalog, goals, reading_stats, shelf
from marifa.services.catalog import BookSort
from marifa.services.events import BookFinished, ReadingLogged
from marifa.services.exceptions import InvalidInputError
from marifa.services.reading_stats import Period, StatsRange, period_for
from marifa.services.shelf import ShelfSection
from marifa.services.users import TelegramProfile, sync_telegram_user
from tests.telegram_harness import BotHarness
from tests.test_api import auth
from tests.test_bot_flows import UID, onboard

TZ = ZoneInfo("Asia/Tashkent")
TODAY = date(2026, 11, 28)  # shanba


async def make_user(session: AsyncSession, telegram_id: int) -> User:
    return (
        await sync_telegram_user(session, TelegramProfile(telegram_id=telegram_id, first_name="T"))
    ).user


async def book_id(session: AsyncSession, slug: str) -> int:
    return (await session.execute(select(Book.id).where(Book.slug == slug))).scalar_one()


# ───────────────────────────── Davrlar ─────────────────────────────


def test_periods() -> None:
    assert period_for(GoalPeriod.DAY, TODAY) == Period(TODAY, TODAY)
    assert period_for(GoalPeriod.WEEK, TODAY) == Period(date(2026, 11, 23), date(2026, 11, 29))
    assert period_for(GoalPeriod.MONTH, TODAY) == Period(date(2026, 11, 1), date(2026, 11, 30))
    assert period_for(GoalPeriod.MONTH, date(2028, 2, 10)).end == date(2028, 2, 29)
    assert period_for(GoalPeriod.YEAR, TODAY) == Period(date(2026, 1, 1), date(2026, 12, 31))
    week = period_for(GoalPeriod.WEEK, TODAY)
    assert week.key(GoalPeriod.WEEK) == "2026-W48"
    assert period_for(GoalPeriod.MONTH, TODAY).key("month") == "2026-11"


# ───────────────────────────── Javon ─────────────────────────────


async def test_status_flow_and_finish_event(session: AsyncSession) -> None:
    user = await make_user(session, 1)
    sarob = await book_id(session, "sarob")
    change = await shelf.set_status(
        session, user_id=user.id, book_id=sarob, status=ShelfStatus.WANT
    )
    assert change.events == [] and change.entry is not None and change.entry.status == "want"

    change = await shelf.set_status(
        session, user_id=user.id, book_id=sarob, status=ShelfStatus.READING
    )
    assert change.entry is not None and change.entry.started_at is not None

    finished = await shelf.set_status(
        session, user_id=user.id, book_id=sarob, status=ShelfStatus.FINISHED
    )
    assert finished.events == [BookFinished(user_id=user.id, book_id=sarob)]
    # Takroriy “tugatdim” yangi hodisa bermaydi
    again = await shelf.set_status(
        session, user_id=user.id, book_id=sarob, status=ShelfStatus.FINISHED
    )
    assert again.events == []

    await shelf.rate(session, user_id=user.id, book_id=sarob, rating=5)
    with pytest.raises(InvalidInputError):
        await shelf.rate(session, user_id=user.id, book_id=sarob, rating=6)
    stats = await shelf.book_reader_stats(session, sarob)
    assert (stats.readers, stats.rating_avg, stats.rating_count) == (1, 5.0, 1)


async def test_rating_requires_finished(session: AsyncSession) -> None:
    user = await make_user(session, 2)
    sarob = await book_id(session, "sarob")
    await shelf.set_status(session, user_id=user.id, book_id=sarob, status=ShelfStatus.READING)
    with pytest.raises(InvalidInputError):
        await shelf.rate(session, user_id=user.id, book_id=sarob, rating=4)


async def test_favorites_counts_and_sections(session: AsyncSession) -> None:
    user = await make_user(session, 3)
    a, b = await book_id(session, "sarob"), await book_id(session, "xamsa")
    await shelf.toggle_favorite(session, user_id=user.id, book_id=a)  # javonga “o‘qimoqchiman”
    await shelf.set_status(session, user_id=user.id, book_id=b, status=ShelfStatus.FINISHED)
    counts = await shelf.section_counts(session, user.id)
    assert counts[ShelfSection.WANT] == 1 and counts[ShelfSection.FINISHED] == 1
    assert counts[ShelfSection.FAVORITES] == 1
    favorites = await shelf.list_section(session, user.id, ShelfSection.FAVORITES)
    assert [i.book.slug for i in favorites.items] == ["sarob"]
    await shelf.toggle_favorite(session, user_id=user.id, book_id=a)
    assert (await shelf.section_counts(session, user.id))[ShelfSection.FAVORITES] == 0


async def test_log_reading_moves_book_to_reading(session: AsyncSession) -> None:
    user = await make_user(session, 4)
    sarob = await book_id(session, "sarob")
    await shelf.set_status(session, user_id=user.id, book_id=sarob, status=ShelfStatus.WANT)
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=sarob, pages=25, minutes=30, today=TODAY
    )
    assert change.entry is not None and change.entry.status == "reading"
    assert change.entry.current_page == 25
    [event] = change.events
    assert isinstance(event, ReadingLogged) and event.log_id > 0
    assert (event.book_id, event.day, event.pages, event.minutes) == (sarob, TODAY, 25, 30)
    # Katalogda yo‘q kitob uchun ham qayd
    await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=10, minutes=0, today=TODAY
    )
    assert await shelf.pages_on(session, user.id, TODAY) == 35


@pytest.mark.parametrize(("pages", "minutes"), [(0, 0), (-1, 10), (1001, 0), (10, 601)])
async def test_log_limits(session: AsyncSession, pages: int, minutes: int) -> None:
    user = await make_user(session, 5)
    with pytest.raises(InvalidInputError):
        await shelf.log_reading(
            session, user_id=user.id, book_id=None, pages=pages, minutes=minutes, today=TODAY
        )


async def test_db_constraints(session: AsyncSession) -> None:
    user = await make_user(session, 6)
    session.add(ReadingLog(user_id=user.id, logged_on=TODAY, pages=0, minutes=0))
    with pytest.raises(IntegrityError):
        await session.flush()
    await session.rollback()
    user = await make_user(session, 7)
    sarob = await book_id(session, "sarob")
    session.add_all(
        [
            ShelfEntry(user_id=user.id, book_id=sarob, status="want"),
            ShelfEntry(user_id=user.id, book_id=sarob, status="reading"),
        ]
    )
    with pytest.raises(IntegrityError):
        await session.flush()


async def test_note(session: AsyncSession) -> None:
    user = await make_user(session, 8)
    sarob = await book_id(session, "sarob")
    change = await shelf.set_note(
        session, user_id=user.id, book_id=sarob, note="  Ajoyib asar  ", today=TODAY
    )
    assert change.entry is not None and change.entry.note == "Ajoyib asar"
    with pytest.raises(InvalidInputError):
        await shelf.set_note(session, user_id=user.id, book_id=sarob, note=" ", today=TODAY)
    with pytest.raises(InvalidInputError):
        await shelf.set_note(session, user_id=user.id, book_id=sarob, note="x" * 2001, today=TODAY)


# ───────────────────────────── Statistika ─────────────────────────────


async def test_streak(session: AsyncSession) -> None:
    user = await make_user(session, 10)
    for offset in (0, 1, 2, 5, 6, 7, 8):
        await shelf.log_reading(
            session, user_id=user.id, book_id=None, pages=5, minutes=0,
            today=TODAY - timedelta(days=offset),
        )  # fmt: skip
    streak = await reading_stats.streak(session, user.id, TODAY)
    assert (streak.current, streak.best, streak.read_today) == (3, 4, True)
    # Kecha bilan tugagan seriya hali uzilmagan
    tomorrow = await reading_stats.streak(session, user.id, TODAY + timedelta(days=1))
    assert (tomorrow.current, tomorrow.read_today) == (3, False)
    broken = await reading_stats.streak(session, user.id, TODAY + timedelta(days=2))
    assert broken.current == 0 and broken.best == 4


async def test_summary_week_and_year(session: AsyncSession) -> None:
    user = await make_user(session, 11)
    sarob = await book_id(session, "sarob")  # badiiy + o‘zbek
    monday = date(2026, 11, 23)
    await shelf.log_reading(
        session, user_id=user.id, book_id=sarob, pages=40, minutes=60, today=monday
    )
    await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=10, minutes=15, today=TODAY
    )
    await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=7, minutes=0, today=date(2026, 3, 3)
    )
    week = await reading_stats.summary(session, user.id, StatsRange.WEEK, TODAY, TZ)
    assert (week.pages, week.minutes, week.reading_days, week.elapsed_days) == (50, 75, 2, 6)
    assert week.series == [40, 0, 0, 0, 0, 10, 0]
    assert week.top_category == "Badiiy adabiyot"
    year = await reading_stats.summary(session, user.id, StatsRange.YEAR, TODAY, TZ)
    assert year.pages == 57 and year.series[2] == 7 and year.series[10] == 50
    everything = await reading_stats.summary(session, user.id, StatsRange.ALL, TODAY, TZ)
    assert everything.pages == 57 and everything.series == []


async def test_goal_progress_books_and_pages(session: AsyncSession) -> None:
    user = await make_user(session, 12)
    books_goal = await goals.set_main_goal(
        session, user.id, GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 12)
    )
    from marifa.core.timeutils import local_today

    today = local_today(TZ)
    for slug in ("sarob", "xamsa", "shum-bola"):
        bid = await book_id(session, slug)
        # O‘qish dalili (qayd) bor kitoblargina marraga kiradi
        await shelf.log_reading(
            session, user_id=user.id, book_id=bid, pages=5, minutes=0, today=today
        )
        await shelf.set_status(session, user_id=user.id, book_id=bid, status=ShelfStatus.FINISHED)
    # Ro‘yxatni to‘ldirish (qaydsiz “tugatdim”) marraga kirmaydi
    await shelf.set_status(
        session,
        user_id=user.id,
        book_id=await book_id(session, "kosmos"),
        status=ShelfStatus.FINISHED,
    )
    progress = await reading_stats.goal_progress(session, books_goal, today, TZ)
    assert (progress.current, progress.target, progress.percent, progress.done) == (
        3,
        12,
        25,
        False,
    )

    pages_goal = await goals.set_main_goal(
        session, user.id, GoalSpec(GoalPeriod.DAY, GoalUnit.PAGES, 20)
    )
    await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=25, minutes=0, today=today
    )
    daily = await reading_stats.goal_progress(session, pages_goal, today, TZ)
    assert daily.done and daily.percent == 100 and daily.key == today.isoformat()


async def test_most_read_and_top_rated_sorts(session: AsyncSession) -> None:
    alice, bob = await make_user(session, 13), await make_user(session, 14)
    sarob, xamsa = await book_id(session, "sarob"), await book_id(session, "xamsa")
    for user, book, rating in ((alice, sarob, 4), (bob, sarob, 2), (alice, xamsa, 5)):
        await shelf.set_status(session, user_id=user.id, book_id=book, status=ShelfStatus.FINISHED)
        await shelf.rate(session, user_id=user.id, book_id=book, rating=rating)
    most = await catalog.list_books(session, sort=BookSort.MOST_READ, today=TODAY)
    assert [b.slug for b in most.items] == ["sarob", "xamsa"]
    top = await catalog.list_books(session, sort=BookSort.TOP_RATED, today=TODAY)
    assert [b.slug for b in top.items] == ["xamsa", "sarob"]


# ───────────────────────────── Bot e2e ─────────────────────────────


async def open_book(h: BotHarness, query: str, label: str) -> None:
    await h.send(UID, query)
    await h.click(UID, label)


async def test_shelf_flow_in_bot(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await onboard(h)
    await open_book(h, "Sarob", "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_ADD_TO_SHELF)
    assert "javoningizning qaysi bo‘limiga" in h.last_text(UID)
    await h.click(UID, texts.SHELF_STATUS["reading"])
    card = h.last_text(UID)
    assert "🗂 <b>Javoningizda:</b> 📖 Hozir o‘qiyapman" in card

    # O‘qishni qayd etish: tugma + matn
    await h.click(UID, texts.BTN_LOG_READING)
    assert "Bugun nechta sahifa o‘qidingiz?" in h.last_text(UID)
    await h.send(UID, "5000")
    assert h.last_text(UID) == texts.LOG_PAGES_INVALID.format(max=1000)
    await h.send(UID, "35")
    assert "35 sahifa" in h.last_text(UID)
    await h.click(UID, "45 daqiqa")
    card = h.last_text(UID)
    assert card.startswith("✅ Qayd etildi: 35 sahifa · 45 daqiqa. Bugun jami: <b>35</b> sahifa.")
    assert "35-sahifa" in card
    await h.click(UID, texts.BTN_LOG_READING)
    await h.click(UID, "20")
    await h.click(UID, texts.BTN_MINUTES_SKIP)
    assert "Bugun jami: <b>55</b> sahifa" in h.last_text(UID)

    # Sevimli, qayd, tugatish va baholash
    await h.click(UID, texts.BTN_FAVORITE_OFF)
    assert texts.BOOK_SHELF_FAVORITE.strip() in h.last_text(UID)
    await h.click(UID, texts.BTN_NOTE)
    await h.send(UID, "Saidiy obrazi juda kuchli chizilgan.")
    assert h.last_text(UID).startswith(texts.NOTE_SAVED)
    assert "📝 <i>Saidiy obrazi juda kuchli chizilgan.</i>" in h.last_text(UID)

    await h.click(UID, texts.BTN_SHELF_STATUS.format(status=texts.SHELF_STATUS["reading"]))
    await h.click(UID, texts.SHELF_STATUS["finished"])
    assert "«Sarob» tugatildi" in h.last_text(UID)
    await h.click(UID, "5 ⭐")
    card = h.last_text(UID)
    assert "⭐ Bahoyingiz: ⭐⭐⭐⭐⭐" in card
    assert "⭐ 5,0 · 1 ta baho" in card and "📗 1 kishi o‘qigan" in card

    entry = (await session.execute(select(ShelfEntry))).scalar_one()
    assert (entry.status, entry.rating, entry.is_favorite) == ("finished", 5, True)

    # Javon bo‘limlari
    await h.click(UID, texts.BTN_HOME)
    await h.click(UID, texts.MENU_LIBRARY)
    await h.click(UID, texts.BTN_MY_SHELF)
    shelf_text = h.last_text(UID)
    assert "✅ Tugatdim — <b>1</b>" in shelf_text and "❤️ Sevimlilarim — <b>1</b>" in shelf_text
    await h.click(UID, "✅ Tugatdim · 1")
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_BACK)
    assert "<b>✅ Tugatdim</b>" in h.last_text(UID)

    # Olib tashlash (tasdiq bilan)
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_REMOVE)
    await h.click(UID, texts.BTN_REMOVE_YES)
    assert h.last_toast(UID)[0] == texts.REMOVED
    assert texts.BTN_ADD_TO_SHELF in h.labels(UID)
    # O‘qish qaydlari statistikada qoladi
    assert (
        await shelf.pages_on(
            session,
            (await session.execute(select(User))).scalar_one().id,
            (await session.execute(select(ReadingLog.logged_on))).scalars().first(),
        )
        == 55
    )


async def test_stats_screen_and_profile(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.click(UID, texts.BTN_TO_MENU)
    await h.click(UID, texts.MENU_STATS)
    stats = h.last_text(UID)
    assert "📊 <b>Statistikam</b>  ·  Bu hafta" in stats
    assert texts.STATS_EMPTY_HINT.strip()[:20] in stats
    assert "🎯 Yiliga 12 ta kitob: <b>0/12</b> (0%)" in stats

    await h.click(UID, texts.BTN_LOG)
    await h.click(UID, texts.BTN_LOG_OTHER)
    await h.click(UID, "50")
    await h.click(UID, "1 soat")
    stats = h.last_text(UID)
    assert stats.startswith("✅ Qayd etildi: 50 sahifa · 1 soat")
    assert "📄 Sahifalar: <b>50</b>" in stats and "<pre>" in stats
    assert "🔥 Uzluksiz o‘qish: <b>1</b> kun" in stats

    await h.click(UID, texts.STATS_TABS["year"])
    assert "Bu yil" in h.last_text(UID) and "Yan" in h.last_text(UID)
    await h.click(UID, texts.STATS_TABS["all"])
    assert "Barcha vaqt" in h.last_text(UID)

    await h.send(UID, "/profile")
    profile = h.last_text(UID)
    assert "📄 O‘qilgan sahifalar: <b>50</b>" in profile
    assert "🎯 Maqsad: Yiliga 12 ta kitob — 0/12" in profile
    await h.send(UID, "/menu")
    assert "🎯 Yiliga 12 ta kitob — 0/12" in h.last_text(UID)


async def test_daily_goal_can_be_added(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/settings")
    await h.click(UID, texts.BTN_SET_GOAL)
    await h.click(UID, texts.BTN_GOAL_ADD)
    await h.click(UID, texts.BTN_GOAL_CUSTOM)
    await h.click(UID, texts.PERIOD_BUTTONS["day"])
    assert texts.UNIT_BUTTONS["books"] not in h.labels(UID)  # kuniga kitob — real emas
    await h.click(UID, texts.UNIT_BUTTONS["pages"])
    await h.send(UID, "30")
    goals_text = h.last_text(UID)
    assert goals_text.startswith(texts.GOAL_ADDED)
    # Parallel marralar: kunlik va onboarding’dagi yillik
    assert "<b>Kuniga 30 sahifa</b>" in goals_text and "<b>Yiliga 12 ta kitob</b>" in goals_text


# ───────────────────────────── API ─────────────────────────────


async def test_reading_api(client: httpx.AsyncClient, session: AsyncSession) -> None:
    sarob = await book_id(session, "sarob")
    headers = auth(777)
    assert (await client.get("/api/v1/shelf")).status_code == 401

    put = await client.put(f"/api/v1/shelf/{sarob}", json={"status": "reading"}, headers=headers)
    assert put.status_code == 200 and put.json()["status"] == "reading"
    bad = await client.put(f"/api/v1/shelf/{sarob}", json={"status": "nope"}, headers=headers)
    assert bad.status_code == 422

    log = await client.post(
        "/api/v1/reading-logs", json={"book_id": sarob, "pages": 30, "minutes": 20}, headers=headers
    )
    assert log.status_code == 201 and log.json()["pages_today"] == 30
    too_much = await client.post("/api/v1/reading-logs", json={"pages": 5000}, headers=headers)
    assert too_much.status_code == 422

    done = await client.put(
        f"/api/v1/shelf/{sarob}", json={"status": "finished", "rating": 4, "is_favorite": True},
        headers=headers,
    )  # fmt: skip
    assert done.json()["rating"] == 4 and done.json()["is_favorite"] is True

    shelf_page = (await client.get("/api/v1/shelf?section=finished", headers=headers)).json()
    assert shelf_page["total"] == 1 and shelf_page["counts"]["favorites"] == 1

    stats = (await client.get("/api/v1/stats?range=week", headers=headers)).json()
    assert stats["pages"] == 30 and stats["books_finished"] == 1 and len(stats["series"]) == 7

    detail = (await client.get(f"/api/v1/books/{sarob}", headers=headers)).json()
    assert (detail["my_status"], detail["my_rating"], detail["readers"]) == ("finished", 4, 1)

    top = (await client.get("/api/v1/books?sort=top_rated")).json()
    assert [b["slug"] for b in top["items"]] == ["sarob"]

    assert (await client.delete(f"/api/v1/shelf/{sarob}", headers=headers)).status_code == 204
