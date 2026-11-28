"""Sprint 4: tangalar, XP, marralar, kunlik vazifalar, yutuqlar, do‘kon, eslatmalar."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.bot import texts
from marifa.bot.scheduler import claim_due, send_due_reminders
from marifa.config import Settings
from marifa.core import economy
from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit
from marifa.core.goals import GoalSpec
from marifa.core.timeutils import local_today
from marifa.db.models import (
    Book,
    CoinTransaction,
    GoalCompletion,
    Purchase,
    ShelfStatus,
    User,
    UserAchievement,
    XpEvent,
)
from marifa.services import goals, rewards, shelf, shop
from marifa.services.events import BookViewed, GoalsChecked, QuizCompleted
from marifa.services.exceptions import InsufficientCoinsError
from marifa.services.users import TelegramProfile, sync_telegram_user
from tests.telegram_harness import BotHarness
from tests.test_api import auth
from tests.test_bot_flows import UID, onboard

TZ = ZoneInfo("Asia/Tashkent")


async def make_user(session: AsyncSession, telegram_id: int, coins: int = 0) -> User:
    user = (
        await sync_telegram_user(session, TelegramProfile(telegram_id=telegram_id, first_name="T"))
    ).user
    user.onboarded_at = datetime.now(UTC)
    user.coin_balance = coins
    await session.flush()
    return user


async def book_id(session: AsyncSession, slug: str) -> int:
    return (await session.execute(select(Book.id).where(Book.slug == slug))).scalar_one()


async def finish(session: AsyncSession, user: User, slug: str, *, verified: bool, today: date):  # type: ignore[no-untyped-def]
    bid = await book_id(session, slug)
    if verified:
        await shelf.log_reading(
            session, user_id=user.id, book_id=bid, pages=5, minutes=0, today=today
        )
    change = await shelf.set_status(
        session, user_id=user.id, book_id=bid, status=ShelfStatus.FINISHED
    )
    return await rewards.process(session, user, change.events, today=today, tz=TZ)


async def coins_for(session: AsyncSession, user: User, reason: CoinReason) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.user_id == user.id, CoinTransaction.reason == reason.value
        )
    )
    return int(value or 0)


# ───────────────────────────── Kitob tugatish ─────────────────────────────


async def test_verified_finish_is_rewarded_once(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 1)
    outcome = await finish(session, user, "sarob", verified=True, today=today)
    assert await coins_for(session, user, CoinReason.BOOK_FINISHED) == economy.BOOK_FINISHED_COINS
    assert any("Kitob tugatildi" in n for n in outcome.notices)
    assert any("Ilk kitob" in n for n in outcome.notices)  # yutuq
    # Qayta “tugatish” — mukofot yo‘q
    bid = await book_id(session, "sarob")
    await shelf.set_status(session, user_id=user.id, book_id=bid, status=ShelfStatus.READING)
    change = await shelf.set_status(
        session, user_id=user.id, book_id=bid, status=ShelfStatus.FINISHED
    )
    await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert await coins_for(session, user, CoinReason.BOOK_FINISHED) == economy.BOOK_FINISHED_COINS


async def test_backfilled_finish_gives_no_coins(session: AsyncSession) -> None:
    user = await make_user(session, 2)
    outcome = await finish(session, user, "sarob", verified=False, today=local_today(TZ))
    assert outcome.notices == [texts.REWARD_UNVERIFIED]
    assert await coins_for(session, user, CoinReason.BOOK_FINISHED) == 0
    assert await session.scalar(select(func.count()).select_from(UserAchievement)) == 0


async def test_daily_earn_cap(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 3)
    slugs = ["sarob", "xamsa", "shum-bola", "kosmos", "xudbin-gen", "muqaddima", "sapiens"]
    capped = False
    for slug in slugs:
        outcome = await finish(session, user, slug, verified=True, today=today)
        capped |= outcome.capped
    assert capped
    capped_total = await session.scalar(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.user_id == user.id,
            CoinTransaction.reason.in_([r.value for r in economy.CAPPED_REASONS]),
        )
    )
    assert capped_total == economy.DAILY_EARN_CAP


# ───────────────────────────── XP va daraja ─────────────────────────────


async def test_pages_give_xp_with_daily_cap_and_level_up(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 4)
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=150, minutes=0, today=today
    )
    outcome = await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert user.xp >= 150
    assert any("Yangi daraja" in n for n in outcome.notices)
    for _ in range(3):
        change = await shelf.log_reading(
            session, user_id=user.id, book_id=None, pages=200, minutes=0, today=today
        )
        await rewards.process(session, user, change.events, today=today, tz=TZ)
    page_xp = await session.scalar(
        select(func.sum(XpEvent.amount)).where(XpEvent.reason == "pages")
    )
    assert page_xp == economy.XP_PAGES_DAILY_CAP


# ───────────────────────────── Marralar ─────────────────────────────


async def test_goal_completion_rewarded_once_per_period(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 5)
    await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.DAY, GoalUnit.PAGES, 20))
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=25, minutes=0, today=today
    )
    outcome = await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert any("Marra bajarildi: Kuniga 20 sahifa" in n for n in outcome.notices)
    assert await coins_for(session, user, CoinReason.DAILY_GOAL) == 5

    # Marrani o‘chirib, qayta qo‘yish — bugungi mukofot qayta berilmaydi
    [goal] = await goals.list_active(session, user.id)
    await goals.archive_goal(session, user.id, goal.id)
    await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.DAY, GoalUnit.PAGES, 20))
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=5, minutes=0, today=today
    )
    await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert await coins_for(session, user, CoinReason.DAILY_GOAL) == 5
    assert await session.scalar(select(func.count()).select_from(GoalCompletion)) == 1


async def test_tiny_goals_are_celebrated_but_not_paid(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 6)
    await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 1))
    outcome = await finish(session, user, "sarob", verified=True, today=today)
    assert any("kattaroq marralar" in n for n in outcome.notices)
    assert await coins_for(session, user, CoinReason.YEARLY_GOAL) == 0


def test_goal_reward_thresholds() -> None:
    assert not economy.goal_is_rewardable(GoalPeriod.DAY, GoalUnit.PAGES, 5)
    assert economy.goal_is_rewardable(GoalPeriod.DAY, GoalUnit.PAGES, 10)
    assert not economy.goal_is_rewardable(GoalPeriod.YEAR, GoalUnit.BOOKS, 11)
    assert economy.goal_is_rewardable(GoalPeriod.YEAR, GoalUnit.BOOKS, 12)


async def test_max_active_goals(session: AsyncSession) -> None:
    user = await make_user(session, 7)
    specs = [
        GoalSpec(GoalPeriod.DAY, GoalUnit.PAGES, 20),
        GoalSpec(GoalPeriod.WEEK, GoalUnit.BOOKS, 1),
        GoalSpec(GoalPeriod.WEEK, GoalUnit.PAGES, 200),
        GoalSpec(GoalPeriod.MONTH, GoalUnit.BOOKS, 2),
        GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 12),
    ]
    for spec in specs:
        await goals.set_main_goal(session, user.id, spec)
    from marifa.services.exceptions import InvalidInputError

    with pytest.raises(InvalidInputError):
        await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.YEAR, GoalUnit.PAGES, 5000))
    # Xuddi shu davr/birlikni almashtirish — chegaraga kirmaydi
    await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 24))
    assert len(await goals.list_active(session, user.id)) == 5


# ───────────────────────────── Kunlik vazifalar ─────────────────────────────


async def test_all_daily_tasks_bonus(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 8)
    bid = await book_id(session, "sarob")
    events = [
        GoalsChecked(user.id, today),
        BookViewed(user.id, bid, today),
        QuizCompleted(user.id, "daily:test", correct=1, total=5, day=today),
    ]
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=bid, pages=25, minutes=0, today=today
    )
    events += change.events
    note = await shelf.set_note(session, user_id=user.id, book_id=bid, note="Zo‘r", today=today)
    events += note.events
    outcome = await rewards.process(session, user, events, today=today, tz=TZ)
    assert any(texts.REWARD_ALL_TASKS in n for n in outcome.notices)
    # 5 ta vazifa + bonus
    assert await coins_for(session, user, CoinReason.DAILY_TASK) == 5 + 5 + 3 + 5 + 2 + 10
    # Takror — hech narsa
    again = await rewards.process(session, user, [GoalsChecked(user.id, today)], today=today, tz=TZ)
    assert again.notices == []


# ───────────────────────────── Do‘kon ─────────────────────────────


async def test_shop_buy_equip_and_insufficient(session: AsyncSession) -> None:
    user = await make_user(session, 9, coins=200)
    assert await shop.buy(session, user, "frame_wave")
    assert user.coin_balance == 50 and user.profile_frame == "frame_wave"
    assert not await shop.buy(session, user, "frame_wave")  # qayta — yechilmaydi
    assert user.coin_balance == 50
    with pytest.raises(InsufficientCoinsError):
        await shop.buy(session, user, "badge_crown")
    # SAVEPOINT: muvaffaqiyatsiz xarid izsiz, oldingi xarid saqlangan
    assert await session.scalar(select(func.count()).select_from(Purchase)) == 1
    assert await shop.toggle_equip(session, user, "frame_wave") is False
    assert user.profile_frame is None


# ───────────────────────────── Eslatmalar ─────────────────────────────


async def test_reminders_claim_window_and_skip_readers(
    sessionmaker: async_sessionmaker[AsyncSession], settings: Settings, harness: BotHarness
) -> None:
    # 2026-11-28 16:00 UTC = 21:00 Toshkent
    now = datetime(2026, 11, 28, 16, 3, tzinfo=UTC)
    async with sessionmaker() as session:
        due = await make_user(session, 21)
        due.reminder_time = time(21, 0)
        reader = await make_user(session, 22)
        reader.reminder_time = time(21, 0)
        later = await make_user(session, 23)
        later.reminder_time = time(22, 0)
        await shelf.log_reading(
            session, user_id=reader.id, book_id=None, pages=10, minutes=0, today=date(2026, 11, 28)
        )
        await session.commit()

    sent = await send_due_reminders(harness.bot, sessionmaker, settings, now=now)
    assert sent == 1
    assert "Kitob vaqti" in harness.last_text(21)
    assert not harness.fake.chat(22).order  # bugun o‘qigan — eslatma yo‘q
    # Ikkinchi marta (yoki boshqa bot nusxasi) — hech kim qayta olmaydi
    assert await send_due_reminders(harness.bot, sessionmaker, settings, now=now) == 0
    async with sessionmaker() as session:
        assert await claim_due(session, now + timedelta(hours=1), settings) == [
            (await session.execute(select(User.id).where(User.telegram_id == 23))).scalar_one()
        ]


# ───────────────────────────── Bot e2e ─────────────────────────────


async def test_goals_tasks_achievements_in_bot(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.click(UID, texts.BTN_TO_MENU)
    assert "📅 Bugungi vazifalar: 0/5" in h.last_text(UID)
    await h.click(UID, texts.MENU_GOALS)
    goals_text = h.last_text(UID)
    assert "<b>Yiliga 12 ta kitob</b>" in goals_text
    assert "✅ Vazifa bajarildi: O‘z maqsadini tekshirish" in goals_text

    await h.click(UID, texts.BTN_GOAL_ADD)
    await h.click(UID, "Haftasiga 1 ta kitob")
    assert "<b>Haftasiga 1 ta kitob</b>" in h.last_text(UID)
    await h.click(UID, texts.BTN_GOAL_DELETE)
    await h.click(UID, "🗑 Haftasiga 1 ta kitob")
    assert "Haftasiga 1 ta kitob" not in h.last_text(UID)

    await h.click(UID, texts.BTN_DAILY_TASKS)
    tasks = h.last_text(UID)
    assert "Bajarildi: <b>1/5</b>" in tasks and "(0/20)" in tasks

    await h.click(UID, texts.BTN_HOME)
    await h.click(UID, texts.MENU_ACHIEVEMENTS)
    ach = h.last_text(UID)
    assert "🏆 <b>Yutuqlar</b>  ·  0/10" in ach and "🔒 📘 Ilk kitob" in ach


async def test_reading_in_bot_unlocks_rewards(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "Sarob")
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_ADD_TO_SHELF)
    await h.click(UID, texts.SHELF_STATUS["reading"])
    await h.click(UID, texts.BTN_LOG_READING)
    await h.click(UID, "30")
    await h.click(UID, texts.BTN_MINUTES_SKIP)
    card = h.last_text(UID)
    assert "✨ +30 XP" in card and "✅ Vazifa bajarildi: 20 sahifa o‘qish" in card
    await h.click(UID, texts.BTN_SHELF_STATUS.format(status=texts.SHELF_STATUS["reading"]))
    await h.click(UID, texts.SHELF_STATUS["finished"])
    done = h.last_text(UID)
    assert "🎉 Kitob tugatildi: +30 🪙 · +50 XP" in done
    assert "🏆 Yangi yutuq: 📘 Ilk kitob!" in done


async def test_shop_and_reminder_in_bot(harness: BotHarness) -> None:
    h = harness
    await onboard(h)  # 50 tanga
    await h.click(UID, texts.BTN_TO_MENU)
    await h.click(UID, texts.MENU_COINS)
    await h.click(UID, texts.BTN_SHOP)
    await h.click(UID, "🌊 Moviy ramka — 150 🪙")
    assert h.last_toast(UID) == (texts.SHOP_NOT_ENOUGH, True)
    await h.click(UID, texts.BTN_HOME)

    await h.send(UID, "/settings")
    await h.click(UID, texts.BTN_SET_REMINDER_OFF)
    await h.click(UID, "21:00")
    assert "🔔 Eslatma: 21:00" in h.last_text(UID)
    await h.click(UID, texts.BTN_SET_REMINDER_ON.format(time="21:00"))
    await h.click(UID, texts.BTN_REMINDER_OFF)
    assert f"🔔 Eslatma: {texts.OFF}" in h.last_text(UID)


async def test_shop_purchase_in_bot(harness: BotHarness, sessionmaker) -> None:  # type: ignore[no-untyped-def]
    h = harness
    await onboard(h)
    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.telegram_id == UID))).scalar_one()
        user.coin_balance = 400
        await session.commit()
    await h.click(UID, texts.BTN_TO_MENU)
    await h.click(UID, texts.MENU_COINS)
    await h.click(UID, texts.BTN_SHOP)
    await h.click(UID, "✨ Oltin ramka — 300 🪙")
    await h.click(UID, texts.BTN_BUY_YES)
    assert h.last_toast(UID)[0] == texts.SHOP_BOUGHT
    assert "Balansingiz: <b>100</b>" in h.last_text(UID)
    await h.send(UID, "/profile")
    assert "👤 <b>✨ Javlonbek ✨</b>" in h.last_text(UID)


# ───────────────────────────── API ─────────────────────────────


async def test_gamification_api(client: httpx.AsyncClient) -> None:
    headers = auth(777)
    created = await client.post(
        "/api/v1/goals", json={"period": "day", "unit": "pages", "target": 20}, headers=headers
    )
    assert created.status_code == 201 and created.json()["items"][0]["target"] == 20
    bad = await client.post(
        "/api/v1/goals", json={"period": "day", "unit": "books", "target": 1}, headers=headers
    )
    assert bad.status_code == 422

    tasks = (await client.get("/api/v1/tasks/today", headers=headers)).json()
    assert {t["code"]: t["done"] for t in tasks}["check_goals"] is True

    ach = (await client.get("/api/v1/achievements", headers=headers)).json()
    assert len(ach) == 10 and all(a["unlocked_at"] is None for a in ach)

    shop_items = (await client.get("/api/v1/shop", headers=headers)).json()
    assert len(shop_items) == 6
    broke = await client.post("/api/v1/shop/badge_crown/buy", headers=headers)
    assert broke.status_code == 409

    coins_info = (await client.get("/api/v1/coins", headers=headers)).json()
    assert coins_info["transactions"][0]["reason"] == "daily_task"

    saved = await client.patch(
        "/api/v1/me/settings", json={"reminder_time": "21:30"}, headers=headers
    )
    assert saved.status_code == 204
    me = (await client.get("/api/v1/me", headers=headers)).json()
    assert me["reminder_time"] == "21:30"
    assert (
        await client.patch("/api/v1/me/settings", json={"reminder_time": "25:00"}, headers=headers)
    ).status_code == 422
