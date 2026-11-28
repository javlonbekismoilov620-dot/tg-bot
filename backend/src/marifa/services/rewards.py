"""Gamifikatsiya hodisalarini qayta ishlash: tangalar, XP, marralar, kunlik vazifalar, yutuqlar.

Har bir handler servis qaytargan hodisalarni shu yerga uzatadi — natija foydalanuvchiga
ko‘rsatiladigan qisqa xabarlar. Hammasi shu tranzaksiya ichida va idempotent: bir xil hodisa
qayta kelsa (tarmoq takrori, qayta “tugatish”), mukofot ikkinchi marta berilmaydi.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core import economy
from marifa.core.achievements import TIER_REWARDS
from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit
from marifa.core.levels import level_for_xp
from marifa.core.tasks import ALL_TASKS_BONUS, DAILY_PAGES_TASK, DAILY_TASKS, TASKS_BY_CODE
from marifa.db.models import GoalCompletion, User
from marifa.services import (
    achievements,
    clubs,
    coins,
    daily_tasks,
    goals,
    reading_stats,
    recommender,
    referral,
    shelf,
    xp,
)
from marifa.services.events import (
    BookFinished,
    BookViewed,
    Event,
    GoalsChecked,
    NoteWritten,
    QuizCompleted,
    ReadingLogged,
    ReviewMarkedHelpful,
    ReviewPublished,
)


@dataclass(slots=True)
class Outcome:
    notices: list[str] = field(default_factory=list)
    coins: int = 0
    xp: int = 0
    capped: bool = False


def _reward_line(prefix: str, coins_amount: int, xp_amount: int) -> str:
    from marifa.bot import texts  # matnlar taqdimot qatlamida

    parts = []
    if coins_amount:
        parts.append(texts.REWARD_COINS.format(n=coins_amount))
    if xp_amount:
        parts.append(texts.REWARD_XP.format(n=xp_amount))
    return f"{prefix} {' · '.join(parts)}".rstrip() if parts else prefix


class _Engine:
    def __init__(self, session: AsyncSession, user: User, today: date, tz: ZoneInfo) -> None:
        from marifa.bot import texts

        self.texts = texts
        self.session = session
        self.user = user
        self.today = today
        self.tz = tz
        self.day_start = datetime.combine(today, time.min, tzinfo=tz)
        self.out = Outcome()

    async def give(
        self, *, coins_amount: int, xp_amount: int, reason: CoinReason, key: str, label: str
    ) -> bool:
        """Tanga va XP beradi. Mukofot avval berilgan bo‘lsa — `False`."""
        given_coins = 0
        if coins_amount:
            award = await coins.reward(
                self.session,
                user_id=self.user.id,
                amount=coins_amount,
                reason=reason,
                idempotency_key=key,
                day_start=self.day_start,
                description=label,
            )
            if award is None:
                return False
            given_coins = award.amount
            self.out.capped |= award.capped
        given_xp = await xp.award(
            self.session, self.user, amount=xp_amount, reason=reason.value, key=key
        )
        if coins_amount == 0 and given_xp == 0:
            return False
        self.out.coins += given_coins
        self.out.xp += given_xp
        return True

    # ───────────────────────────── Hodisalar ─────────────────────────────

    async def book_finished(self, event: BookFinished) -> None:
        if not event.verified:
            self.out.notices.append(self.texts.REWARD_UNVERIFIED)
            return
        key = f"book_finished:{self.user.id}:{event.book_id}"
        if await self.give(
            coins_amount=economy.BOOK_FINISHED_COINS,
            xp_amount=economy.BOOK_FINISHED_XP,
            reason=CoinReason.BOOK_FINISHED,
            key=key,
            label=self.texts.COIN_REASONS[CoinReason.BOOK_FINISHED],
        ):
            self.out.notices.append(
                _reward_line(
                    self.texts.REWARD_BOOK, economy.BOOK_FINISHED_COINS, economy.BOOK_FINISHED_XP
                )
            )
        # Tavsiyachi taklif qilgan kitob o‘qib tugatildi — qo‘shimcha rag‘bat.
        since = self.day_start - recommender.service.RECOMMENDATION_BONUS_WINDOW
        if await recommender.was_recommended(
            self.session, self.user.id, event.book_id, since
        ) and await self.give(
            coins_amount=economy.RECOMMENDED_BOOK_COINS,
            xp_amount=economy.RECOMMENDED_BOOK_XP,
            reason=CoinReason.RECOMMENDED_BOOK,
            key=f"recommended:{self.user.id}:{event.book_id}",
            label=self.texts.COIN_REASONS[CoinReason.RECOMMENDED_BOOK],
        ):
            self.out.notices.append(
                _reward_line(
                    self.texts.REWARD_RECOMMENDED,
                    economy.RECOMMENDED_BOOK_COINS,
                    economy.RECOMMENDED_BOOK_XP,
                )
            )

    async def reading_logged(self, event: ReadingLogged) -> None:
        if event.pages:
            earned = await xp.earned_since(self.session, self.user.id, "pages", self.day_start)
            amount = min(event.pages * economy.XP_PER_PAGE, economy.XP_PAGES_DAILY_CAP - earned)
            if amount > 0:
                given = await xp.award(
                    self.session, self.user, amount=amount, reason="pages",
                    key=f"pages:{self.user.id}:{event.log_id}",
                )  # fmt: skip
                if given:
                    self.out.xp += given
                    self.out.notices.append(self.texts.REWARD_XP_LINE.format(n=given))
        if await shelf.pages_on(self.session, self.user.id, self.today) >= DAILY_PAGES_TASK:
            await self.task("read_pages")

    async def task(self, code: str) -> None:
        if not await daily_tasks.complete(self.session, self.user.id, self.today, code):
            return
        task = TASKS_BY_CODE[code]
        await self.give(
            coins_amount=task.coins, xp_amount=task.xp, reason=CoinReason.DAILY_TASK,
            key=f"task:{self.user.id}:{self.today.isoformat()}:{code}", label=task.title,
        )  # fmt: skip
        self.out.notices.append(
            _reward_line(self.texts.REWARD_TASK.format(title=task.title), task.coins, task.xp)
        )
        done = await daily_tasks.done_codes(self.session, self.user.id, self.today)
        if done >= {t.code for t in DAILY_TASKS}:
            bonus_coins, bonus_xp = ALL_TASKS_BONUS
            if await self.give(
                coins_amount=bonus_coins, xp_amount=bonus_xp, reason=CoinReason.DAILY_TASK,
                key=f"task:{self.user.id}:{self.today.isoformat()}:all", label="all",
            ):  # fmt: skip
                self.out.notices.append(
                    _reward_line(self.texts.REWARD_ALL_TASKS, bonus_coins, bonus_xp)
                )

    async def evaluate_goals(self) -> None:
        for goal in await goals.list_active(self.session, self.user.id):
            progress = await reading_stats.goal_progress(self.session, goal, self.today, self.tz)
            if not progress.done:
                continue
            inserted = (
                await self.session.execute(
                    insert(GoalCompletion)
                    .values(
                        user_id=self.user.id, goal_id=goal.id, period=goal.period,
                        unit=goal.unit, target=goal.target, period_key=progress.key,
                    )
                    .on_conflict_do_nothing()
                    .returning(GoalCompletion.id)
                )
            ).scalar_one_or_none()  # fmt: skip
            if inserted is None:
                continue
            from marifa.bot.views.format import goal_text

            title = goal_text(goal.period, goal.unit, goal.target)
            period, unit = GoalPeriod(goal.period), GoalUnit(goal.unit)
            rule = economy.GOAL_REWARDS[period]
            if not economy.goal_is_rewardable(period, unit, goal.target):
                self.out.notices.append(self.texts.REWARD_GOAL_SMALL.format(goal=title))
                continue
            key = f"goal:{self.user.id}:{goal.period}:{goal.unit}:{progress.key}"
            await self.give(
                coins_amount=rule.coins, xp_amount=rule.xp, reason=rule.reason, key=key, label=title
            )
            self.out.notices.append(
                _reward_line(self.texts.REWARD_GOAL.format(goal=title), rule.coins, rule.xp)
            )

    async def evaluate_marathons(self) -> None:
        for marathon in await clubs.completed_now(self.session, self.user.id, self.today, self.tz):
            await self.give(
                coins_amount=marathon.reward_coins, xp_amount=100, reason=CoinReason.MARATHON,
                key=f"marathon:{marathon.id}:{self.user.id}", label=marathon.title,
            )  # fmt: skip
            self.out.notices.append(
                _reward_line(
                    self.texts.REWARD_MARATHON.format(title=marathon.title),
                    marathon.reward_coins,
                    100,
                )
            )

    async def evaluate_achievements(self) -> None:
        for achievement in await achievements.unlock_new(self.session, self.user.id, self.today):
            reward_coins, reward_xp = TIER_REWARDS[achievement.tier]
            await self.give(
                coins_amount=reward_coins, xp_amount=reward_xp, reason=CoinReason.ACHIEVEMENT,
                key=f"achievement:{self.user.id}:{achievement.code}", label=achievement.title,
            )  # fmt: skip
            self.out.notices.append(
                _reward_line(
                    self.texts.REWARD_ACHIEVEMENT.format(
                        emoji=achievement.emoji, title=achievement.title
                    ),
                    reward_coins,
                    reward_xp,
                )
            )

    async def review_helpful(self, event: ReviewMarkedHelpful) -> None:
        if event.helpful_votes < economy.REVIEW_HELPFUL_VOTES or event.author_id == self.user.id:
            return
        author = await self.session.get(User, event.author_id)
        if author is None:
            return
        # Mukofot sharh muallifiga — ovoz berganga emas.
        author_engine = _Engine(self.session, author, self.today, self.tz)
        await author_engine.give(
            coins_amount=economy.REVIEW_COINS, xp_amount=30, reason=CoinReason.QUALITY_REVIEW,
            key=f"review:{event.review_id}", label=self.texts.COIN_REASONS[CoinReason.QUALITY_REVIEW],
        )  # fmt: skip

    async def quiz_completed(self, event: QuizCompleted) -> None:
        await self.task("quiz")
        if event.correct >= economy.QUIZ_MIN_CORRECT and await self.give(
            coins_amount=economy.QUIZ_COINS, xp_amount=event.correct * 5,
            reason=CoinReason.QUIZ, key=f"quiz:{self.user.id}:{event.quiz_key}",
            label=self.texts.COIN_REASONS[CoinReason.QUIZ],
        ):  # fmt: skip
            self.out.notices.append(
                _reward_line(self.texts.REWARD_QUIZ, economy.QUIZ_COINS, event.correct * 5)
            )


async def process(
    session: AsyncSession,
    user: User,
    events: Sequence[Event],
    *,
    today: date,
    tz: ZoneInfo,
) -> Outcome:
    if not events:
        return Outcome()
    engine = _Engine(session, user, today, tz)
    level_before = level_for_xp(user.xp).level
    goals_changed = False

    for event in events:
        match event:
            case BookFinished():
                goals_changed = True
                await engine.book_finished(event)
            case ReadingLogged():
                goals_changed = True
                await engine.reading_logged(event)
            case NoteWritten() | ReviewPublished():
                await engine.task("write_note")
            case BookViewed():
                await engine.task("discover_book")
            case GoalsChecked():
                await engine.task("check_goals")
            case QuizCompleted():
                await engine.quiz_completed(event)
            case ReviewMarkedHelpful():
                await engine.review_helpful(event)

    if goals_changed:
        await engine.evaluate_goals()
        await engine.evaluate_marathons()
        # Taklif qilgan do‘stga mukofot — bu foydalanuvchi haqiqatan o‘qishni boshlaganda.
        await referral.maybe_reward(session, user)
    await engine.evaluate_achievements()

    level_after = level_for_xp(user.xp).level
    if level_after.number > level_before.number:
        engine.out.notices.append(
            engine.texts.REWARD_LEVEL_UP.format(emoji=level_after.emoji, title=level_after.title)
        )
    if engine.out.capped:
        engine.out.notices.append(engine.texts.REWARD_CAPPED.format(cap=economy.DAILY_EARN_CAP))
    await session.flush()
    return engine.out
