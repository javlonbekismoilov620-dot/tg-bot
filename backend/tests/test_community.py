"""Sprint 5: sharhlar, moderatsiya, reyting, viktorina, klublar, marafonlar, referral."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.bot import texts
from marifa.core import economy
from marifa.core.enums import AuditAction, CoinReason
from marifa.core.timeutils import local_today
from marifa.db.models import AuditLog, Book, CoinTransaction, QuizQuestion, ShelfStatus, User
from marifa.services import clubs, leaderboard, quiz, readers, referral, reviews, rewards, shelf
from marifa.services.leaderboard import Metric
from marifa.services.quiz import QuizKind
from marifa.services.reading_stats import period_for
from marifa.services.reviews import ReviewRejected
from marifa.services.users import TelegramProfile, sync_telegram_user
from tests.telegram_harness import BotHarness
from tests.test_api import auth
from tests.test_bot_flows import ADMIN_UID, UID, onboard

TZ = ZoneInfo("Asia/Tashkent")
GOOD_REVIEW = "Juda ta’sirli asar. Qahramonlar ruhiyati chuqur ochilgan, til ham boy va jonli."


async def make_user(session: AsyncSession, telegram_id: int, *, public: bool = True) -> User:
    user = (
        await sync_telegram_user(
            session,
            TelegramProfile(telegram_id=telegram_id, first_name=f"Kitobxon{telegram_id % 100}"),
        )
    ).user
    user.onboarded_at = datetime.now(UTC)
    user.is_profile_public = public
    user.show_in_leaderboard = public
    await session.flush()
    return user


async def book_id(session: AsyncSession, slug: str) -> int:
    return (await session.execute(select(Book.id).where(Book.slug == slug))).scalar_one()


def day_start(today: date) -> datetime:
    return datetime.combine(today, time.min, tzinfo=TZ)


async def write(session: AsyncSession, user: User, slug: str, text: str = GOOD_REVIEW):  # type: ignore[no-untyped-def]
    bid = await book_id(session, slug)
    if await shelf.get_entry(session, user.id, bid) is None:
        await shelf.set_status(session, user_id=user.id, book_id=bid, status=ShelfStatus.READING)
    today = local_today(TZ)
    return await reviews.publish(
        session, user=user, book_id=bid, text=text, today=today, day_start=day_start(today)
    )


# ───────────────────────────── Sharhlar ─────────────────────────────


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("Zo‘r kitob", "too_short"),
        ("Ajoyib kitob, batafsil: https://example.org havolada o‘qing", "links"),
        ("Hamma o‘qisin, kanalim @kitob_kanal da muhokama bor, keling", "links"),
        ("BU JUDA AJOYIB VA ZO‘R KITOB HAMMAGA TAVSIYA QILAMAN", "caps"),
        ("Zo‘r zo‘r zo‘r kitob!!!!!!!!!!!! hammaga tavsiya", "spam"),
        ("x " * 1100, "too_long"),
    ],
)
def test_review_validation(text: str, reason: str) -> None:
    with pytest.raises(ReviewRejected) as exc:
        reviews.validate_text(text)
    assert exc.value.reason == reason


async def test_review_requires_shelf_and_daily_limit(session: AsyncSession) -> None:
    user = await make_user(session, 1)
    today = local_today(TZ)
    with pytest.raises(ReviewRejected, match="not_on_shelf"):
        await reviews.publish(
            session, user=user, book_id=await book_id(session, "sarob"), text=GOOD_REVIEW,
            today=today, day_start=day_start(today),
        )  # fmt: skip
    slugs = ["sarob", "xamsa", "shum-bola", "kosmos", "xudbin-gen"]
    for slug in slugs:
        _, events = await write(session, user, slug)
        assert events
    with pytest.raises(ReviewRejected, match="daily_limit"):
        await write(session, user, "muqaddima")
    # Mavjud sharhni tahrirlash limitga kirmaydi
    review, events = await write(session, user, "sarob", GOOD_REVIEW + " Qayta o‘qishga arziydi.")
    assert events == [] and review.text.endswith("arziydi.")


async def test_helpful_votes_reward_author_once(session: AsyncSession) -> None:
    author = await make_user(session, 10)
    review, _ = await write(session, author, "sarob")
    with pytest.raises(Exception, match="own review"):
        await reviews.toggle_helpful(session, review_id=review.id, voter_id=author.id)
    today = local_today(TZ)
    voters = [await make_user(session, 11 + i) for i in range(4)]
    for voter in voters:
        _, events = await reviews.toggle_helpful(session, review_id=review.id, voter_id=voter.id)
        await rewards.process(session, voter, events, today=today, tz=TZ)
    assert review.helpful_count == 4
    paid = await session.scalar(
        select(func.count(CoinTransaction.id)).where(
            CoinTransaction.user_id == author.id,
            CoinTransaction.reason == CoinReason.QUALITY_REVIEW.value,
        )
    )
    assert paid == 1
    # Ovozni qaytarib olish
    await reviews.toggle_helpful(session, review_id=review.id, voter_id=voters[0].id)
    assert review.helpful_count == 3


async def test_reports_auto_hide_and_moderation(session: AsyncSession) -> None:
    author = await make_user(session, 20)
    review, _ = await write(session, author, "sarob")
    reporters = [await make_user(session, 21 + i) for i in range(3)]
    assert await reviews.report(
        session, review_id=review.id, reporter_id=reporters[0].id, reason="spam"
    )
    assert not await reviews.report(
        session, review_id=review.id, reporter_id=reporters[0].id, reason="spam"
    )
    for reporter in reporters[1:]:
        await reviews.report(session, review_id=review.id, reporter_id=reporter.id, reason="abuse")
    assert review.status == "hidden"
    assert await reviews.count_for_book(session, review.book_id) == 0

    moderator = await make_user(session, 30)
    moderator.role = "moderator"
    queue = await reviews.moderation_queue(session)
    assert queue[0].review.id == review.id and queue[0].reports == 3
    await reviews.moderate(session, moderator=moderator, review_id=review.id, decision="keep")
    assert review.status == "published" and review.reports_count == 0
    assert await reviews.open_reports_count(session) == 0

    await reviews.report(
        session, review_id=review.id, reporter_id=(await make_user(session, 31)).id, reason="spam"
    )
    await reviews.moderate(session, moderator=moderator, review_id=review.id, decision="ban")
    assert review.status == "hidden" and author.is_blocked
    actions = (await session.execute(select(AuditLog.action))).scalars().all()
    assert actions.count(AuditAction.CONTENT_MODERATED.value) == 2


# ───────────────────────────── Reyting ─────────────────────────────


async def test_leaderboard_opt_in_and_daily_cap(session: AsyncSession) -> None:
    today = local_today(TZ)
    alice = await make_user(session, 40)
    bob = await make_user(session, 41)
    hidden = await make_user(session, 42, public=False)
    for _ in range(3):  # 3 × 800 = 2400, lekin kuniga 1000 hisoblanadi
        await shelf.log_reading(
            session, user_id=alice.id, book_id=None, pages=800, minutes=0, today=today
        )
    await shelf.log_reading(
        session, user_id=bob.id, book_id=None, pages=300, minutes=0, today=today
    )
    await shelf.log_reading(
        session, user_id=hidden.id, book_id=None, pages=900, minutes=0, today=today
    )

    week = period_for("week", today)
    rows = await leaderboard.top(session, Metric.PAGES, week, TZ)
    assert [(r.user.id, r.value, r.rank) for r in rows] == [(alice.id, 1000, 1), (bob.id, 300, 2)]
    assert (await leaderboard.position(session, bob.id, Metric.PAGES, week, TZ)).rank == 2  # type: ignore[union-attr]
    assert await leaderboard.position(session, hidden.id, Metric.PAGES, week, TZ) is None
    active = await leaderboard.top(session, Metric.ACTIVE, week, TZ)
    assert {r.user.id for r in active} == {alice.id, bob.id}


async def test_public_profile_respects_privacy(session: AsyncSession) -> None:
    public = await make_user(session, 50)
    private = await make_user(session, 51, public=False)
    assert await readers.public_profile(session, private.id, TZ) is None
    profile = await readers.public_profile(session, public.id, TZ)
    assert profile is not None and profile.books == 0


# ───────────────────────────── Viktorina ─────────────────────────────


async def test_quiz_is_same_for_everyone_and_single_attempt(session: AsyncSession) -> None:
    today = local_today(TZ)
    a, b = await make_user(session, 60), await make_user(session, 61)
    qa = await quiz.start(session, a.id, QuizKind.DAILY, today)
    qb = await quiz.start(session, b.id, QuizKind.DAILY, today)
    assert qa.question_ids == qb.question_ids and qa.total == 5
    weekly = await quiz.start(session, a.id, QuizKind.WEEKLY, today)
    assert weekly.total == 10

    events = []
    for index in range(qa.total):
        question = await session.get(QuizQuestion, qa.question_ids[index])
        assert question is not None
        result = await quiz.answer(
            session, qa, index=index, option=question.correct_index, today=today
        )
        assert result.correct
        events += result.events
    assert qa.is_finished and qa.correct == 5
    with pytest.raises(Exception, match="stale"):
        await quiz.answer(session, qa, index=5, option=0, today=today)
    # Qayta “boshlash” — o‘sha urinish
    assert (await quiz.start(session, a.id, QuizKind.DAILY, today)).id == qa.id

    outcome = await rewards.process(session, a, events, today=today, tz=TZ)
    assert any("Viktorina yakunlandi" in n for n in outcome.notices)
    assert any("Viktorina ishlash" in n for n in outcome.notices)


async def test_quiz_stale_index_rejected(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 62)
    attempt = await quiz.start(session, user.id, QuizKind.DAILY, today)
    await quiz.answer(session, attempt, index=0, option=0, today=today)
    with pytest.raises(Exception, match="stale"):
        await quiz.answer(session, attempt, index=0, option=1, today=today)


# ───────────────────────────── Klublar va marafonlar ─────────────────────────────


async def test_clubs_membership(session: AsyncSession) -> None:
    user = await make_user(session, 70)
    club = await clubs.create_club(
        session, slug="klassika", name="Klassika klubi", telegram_url="https://t.me/klassika"
    )
    assert await clubs.toggle_membership(session, club.id, user.id) is True
    assert (await clubs.list_clubs(session))[0].members == 1
    assert await clubs.toggle_membership(session, club.id, user.id) is False
    with pytest.raises(Exception, match="telegram url"):
        await clubs.create_club(session, slug="x", name="X", telegram_url="https://evil.example/")


async def test_marathon_progress_and_reward(session: AsyncSession) -> None:
    today = local_today(TZ)
    user = await make_user(session, 71)
    marathon = await clubs.create_marathon(
        session, slug="test-marafon", title="Sinov marafoni", unit="pages", target=100,
        starts_on=today - timedelta(days=1), ends_on=today + timedelta(days=5), reward_coins=80,
    )  # fmt: skip
    assert await clubs.join(session, marathon, user.id, today)
    assert not await clubs.join(session, marathon, user.id, today)
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=60, minutes=0, today=today
    )
    await rewards.process(session, user, change.events, today=today, tz=TZ)
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=50, minutes=0, today=today
    )
    outcome = await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert any("Marafon marrasi bajarildi" in n for n in outcome.notices)
    change = await shelf.log_reading(
        session, user_id=user.id, book_id=None, pages=10, minutes=0, today=today
    )
    again = await rewards.process(session, user, change.events, today=today, tz=TZ)
    assert not any("Marafon" in n for n in again.notices)
    paid = await session.scalar(
        select(func.sum(CoinTransaction.amount)).where(
            CoinTransaction.user_id == user.id, CoinTransaction.reason == CoinReason.MARATHON.value
        )
    )
    assert paid == 80
    ended = await clubs.create_marathon(
        session, slug="eski", title="Eski", unit="books", target=1,
        starts_on=today - timedelta(days=10), ends_on=today - timedelta(days=1), reward_coins=0,
    )  # fmt: skip
    with pytest.raises(Exception, match="finished"):
        await clubs.join(session, ended, user.id, today)
    assert ended not in await clubs.list_marathons(session, today)


# ───────────────────────────── Referral ─────────────────────────────


async def test_referral_rewarded_on_first_reading_only(session: AsyncSession) -> None:
    today = local_today(TZ)
    inviter = await make_user(session, 80)
    code = await referral.ensure_code(session, inviter)
    assert len(code) == 8 and await referral.ensure_code(session, inviter) == code
    assert not await referral.attach(
        session, inviter, f"ref_{code}"
    )  # o‘zini-o‘zi taklif qilib bo‘lmaydi

    friend = await make_user(session, 81)
    assert await referral.attach(session, friend, f"ref_{code.lower()}")
    assert not await referral.attach(session, friend, f"ref_{code}")  # faqat bir marta
    assert (await referral.stats(session, inviter.id)).invited == 1

    change = await shelf.log_reading(
        session, user_id=friend.id, book_id=None, pages=5, minutes=0, today=today
    )
    await rewards.process(session, friend, change.events, today=today, tz=TZ)
    change = await shelf.log_reading(
        session, user_id=friend.id, book_id=None, pages=5, minutes=0, today=today
    )
    await rewards.process(session, friend, change.events, today=today, tz=TZ)
    stats = await referral.stats(session, inviter.id)
    assert (stats.active, stats.earned) == (1, economy.REFERRAL_COINS)


# ───────────────────────────── Bot e2e ─────────────────────────────


async def test_reviews_in_bot(
    harness: BotHarness, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "Sarob")
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_REVIEWS.format(count=0))
    assert "Hali sharh yo‘q" in h.last_text(UID)
    await h.click(UID, texts.BTN_WRITE_REVIEW)
    await h.send(UID, GOOD_REVIEW)
    assert h.last_text(UID) == texts.REVIEW_REJECTED["not_on_shelf"]

    await h.send(UID, "/start")
    await h.send(UID, "Sarob")
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_ADD_TO_SHELF)
    await h.click(UID, texts.SHELF_STATUS["reading"])
    await h.click(UID, texts.BTN_REVIEWS.format(count=0))
    await h.click(UID, texts.BTN_WRITE_REVIEW)
    await h.send(UID, GOOD_REVIEW)
    published = h.last_text(UID)
    assert published.startswith(texts.REVIEW_PUBLISHED)
    assert "Kitob haqida fikr yozish" in published and "Birinchi sharh" in published
    assert "Javlonbek" in published and texts.BTN_EDIT_REVIEW in h.labels(UID)

    # Boshqa kitobxon: foydali ovoz va shikoyat
    other = 555_002
    await onboard(h, other)
    await h.send(other, "Sarob")
    await h.click(other, "Sarob — Abdulla Qahhor")
    await h.click(other, texts.BTN_REVIEWS.format(count=1))
    await h.click(other, texts.BTN_HELPFUL.format(n=1))
    assert "👍 1" in h.last_text(other) and texts.BTN_HELPFUL_ON.format(n=1) in h.labels(other)
    await h.click(other, texts.BTN_REPORT.format(n=1))
    await h.click(other, texts.REPORT_REASONS["spoiler"])
    assert h.last_toast(other)[0] == texts.REPORT_SENT

    # Moderator (ADMIN_IDS orqali superadmin)
    await onboard(h, ADMIN_UID)
    await h.send(ADMIN_UID, "/moderation")
    assert "ochiq shikoyatlar: 1" in h.last_text(ADMIN_UID)
    await h.click(ADMIN_UID, texts.BTN_MOD_KEEP)
    assert h.last_text(ADMIN_UID) == texts.MODERATION_EMPTY
    # Oddiy foydalanuvchi uchun /moderation mavjud emas
    await h.send(UID, "/moderation")
    assert h.last_text(UID) == texts.FALLBACK


async def test_readers_quiz_and_invite_in_bot(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.click(UID, texts.BTN_TO_MENU)
    await h.click(UID, texts.MENU_READERS)
    assert "Kitobxonlar" in h.last_text(UID)
    await h.click(UID, texts.BTN_LEADERBOARD)
    assert texts.LEADERBOARD_EMPTY in h.last_text(UID)
    await h.click(UID, texts.LEADERBOARD_PERIODS["month"])
    assert "Oy" in h.last_text(UID)
    await h.click(UID, texts.BTN_BACK)

    await h.click(UID, texts.BTN_QUIZ)
    await h.click(UID, texts.BTN_QUIZ_DAILY)
    for n in range(1, 6):
        assert f"Savol {n}/5" in h.last_text(UID)
        first_option = h.labels(UID)[0]
        await h.click(UID, first_option)
        assert ("To‘g‘ri" in h.last_text(UID)) or ("Noto‘g‘ri" in h.last_text(UID))
        await h.click(UID, texts.BTN_QUIZ_RESULT if n == 5 else texts.BTN_QUIZ_NEXT)
    assert "Viktorina yakunlandi" in h.last_text(UID)

    await h.click(UID, texts.BTN_QUIZ)
    assert f"{texts.BTN_QUIZ_DAILY}{texts.QUIZ_DONE_MARK}" in h.labels(UID)
    await h.click(UID, texts.BTN_BACK)
    await h.click(UID, texts.BTN_CLUBS)
    assert h.last_text(UID) == texts.CLUBS_EMPTY
    await h.click(UID, texts.BTN_BACK)
    await h.click(UID, texts.BTN_MARATHONS)
    assert h.last_text(UID) == texts.MARATHONS_EMPTY
    await h.click(UID, texts.BTN_BACK)
    await h.click(UID, texts.BTN_INVITE)
    assert "https://t.me/marifa_bot?start=ref_" in h.last_text(UID)


async def test_referral_link_in_bot(
    harness: BotHarness, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    h = harness
    await onboard(h)
    async with sessionmaker() as session:
        inviter = (await session.execute(select(User).where(User.telegram_id == UID))).scalar_one()
        code = await referral.ensure_code(session, inviter)
        await session.commit()
    friend = 555_009
    await h.send(friend, f"/start ref_{code}")
    async with sessionmaker() as session:
        joined = (
            await session.execute(select(User).where(User.telegram_id == friend))
        ).scalar_one()
        assert joined.referred_by_id == inviter.id


# ───────────────────────────── API ─────────────────────────────


async def test_community_api(client: httpx.AsyncClient, session: AsyncSession) -> None:
    headers = auth(777)
    sarob = await book_id(session, "sarob")
    assert (
        await client.post(
            f"/api/v1/books/{sarob}/reviews", json={"text": GOOD_REVIEW}, headers=headers
        )
    ).status_code == 422
    await client.put(f"/api/v1/shelf/{sarob}", json={"status": "reading"}, headers=headers)
    created = await client.post(
        f"/api/v1/books/{sarob}/reviews", json={"text": GOOD_REVIEW}, headers=headers
    )
    assert created.status_code == 201 and created.json()["created"] is True
    page = (await client.get(f"/api/v1/books/{sarob}/reviews", headers=headers)).json()
    assert page["total"] == 1 and page["items"][0]["is_mine"] is True

    lb = (await client.get("/api/v1/leaderboards/pages?period=week", headers=headers)).json()
    assert lb["rows"] == [] and lb["me"] is None

    state = (await client.get("/api/v1/quiz/daily", headers=headers)).json()
    assert state["total"] == 5 and len(state["options"]) == 4
    answer = await client.post(
        "/api/v1/quiz/daily/answer", json={"index": 0, "option": 1}, headers=headers
    )
    assert answer.status_code == 200 and answer.json()["state"]["index"] == 1
    stale = await client.post(
        "/api/v1/quiz/daily/answer", json={"index": 0, "option": 1}, headers=headers
    )
    assert stale.status_code == 409

    assert (await client.get("/api/v1/clubs", headers=headers)).json() == []
    assert (await client.get("/api/v1/marathons", headers=headers)).json() == []
    referral_info = (await client.get("/api/v1/me/referral", headers=headers)).json()
    assert len(referral_info["code"]) == 8 and referral_info["link"] is None
