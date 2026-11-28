"""O‘qish statistikasi va maqsad progressi. Barcha davrlar biznes vaqt zonasida (Toshkent)."""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from itertools import pairwise
from zoneinfo import ZoneInfo

from sqlalchemy import distinct, extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import GoalPeriod, GoalUnit
from marifa.db.models import (
    BookCategory,
    Category,
    ReadingGoal,
    ReadingLog,
    ShelfEntry,
    ShelfStatus,
)


class StatsRange(StrEnum):
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"
    ALL = "all"


@dataclass(frozen=True, slots=True)
class Period:
    start: date
    end: date  # inklyuziv

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def key(self, period: GoalPeriod | str) -> str:
        """Davr kaliti (idempotentlik uchun): `2026-11-28`, `2026-W48`, `2026-11`, `2026`."""
        match GoalPeriod(period):
            case GoalPeriod.DAY:
                return self.start.isoformat()
            case GoalPeriod.WEEK:
                iso = self.start.isocalendar()
                return f"{iso.year}-W{iso.week:02d}"
            case GoalPeriod.MONTH:
                return f"{self.start.year}-{self.start.month:02d}"
            case _:
                return str(self.start.year)


def period_for(period: GoalPeriod | str, today: date) -> Period:
    match GoalPeriod(period):
        case GoalPeriod.DAY:
            return Period(today, today)
        case GoalPeriod.WEEK:
            start = today - timedelta(days=today.weekday())
            return Period(start, start + timedelta(days=6))
        case GoalPeriod.MONTH:
            return Period(
                today.replace(day=1), today.replace(day=monthrange(today.year, today.month)[1])
            )
        case _:
            return Period(date(today.year, 1, 1), date(today.year, 12, 31))


def range_period(stats_range: StatsRange, today: date) -> Period | None:
    if stats_range is StatsRange.ALL:
        return None
    return period_for(GoalPeriod(stats_range.value), today)


def _bounds(period: Period, tz: ZoneInfo) -> tuple[datetime, datetime]:
    start = datetime.combine(period.start, time.min, tzinfo=tz)
    end = datetime.combine(period.end + timedelta(days=1), time.min, tzinfo=tz)
    return start, end


# ───────────────────────────── Ko‘rsatkichlar ─────────────────────────────


async def pages_in(session: AsyncSession, user_id: int, period: Period | None) -> int:
    stmt = select(func.coalesce(func.sum(ReadingLog.pages), 0)).where(ReadingLog.user_id == user_id)
    if period is not None:
        stmt = stmt.where(ReadingLog.logged_on.between(period.start, period.end))
    return int(await session.scalar(stmt) or 0)


async def minutes_in(session: AsyncSession, user_id: int, period: Period | None) -> int:
    stmt = select(func.coalesce(func.sum(ReadingLog.minutes), 0)).where(
        ReadingLog.user_id == user_id
    )
    if period is not None:
        stmt = stmt.where(ReadingLog.logged_on.between(period.start, period.end))
    return int(await session.scalar(stmt) or 0)


async def books_finished_in(
    session: AsyncSession,
    user_id: int,
    period: Period | None,
    tz: ZoneInfo,
    *,
    verified_only: bool = False,
) -> int:
    stmt = select(func.count(ShelfEntry.id)).where(
        ShelfEntry.user_id == user_id,
        ShelfEntry.status == ShelfStatus.FINISHED,
        ShelfEntry.finished_at.is_not(None),
    )
    if verified_only:
        stmt = stmt.where(ShelfEntry.verified)
    if period is not None:
        start, end = _bounds(period, tz)
        stmt = stmt.where(ShelfEntry.finished_at >= start, ShelfEntry.finished_at < end)
    return int(await session.scalar(stmt) or 0)


async def reading_days_in(session: AsyncSession, user_id: int, period: Period | None) -> int:
    stmt = select(func.count(distinct(ReadingLog.logged_on))).where(ReadingLog.user_id == user_id)
    if period is not None:
        stmt = stmt.where(ReadingLog.logged_on.between(period.start, period.end))
    return int(await session.scalar(stmt) or 0)


async def top_category(session: AsyncSession, user_id: int, period: Period | None) -> str | None:
    """Eng ko‘p sahifa o‘qilgan janr (qayd etilgan kitoblar bo‘yicha)."""
    stmt = (
        select(Category.name, func.sum(ReadingLog.pages).label("pages"))
        .join(BookCategory, BookCategory.book_id == ReadingLog.book_id)
        .join(Category, Category.id == BookCategory.category_id)
        .where(ReadingLog.user_id == user_id, ReadingLog.pages > 0)
        .group_by(Category.name)
        .order_by(func.sum(ReadingLog.pages).desc(), Category.name)
        .limit(1)
    )
    if period is not None:
        stmt = stmt.where(ReadingLog.logged_on.between(period.start, period.end))
    return (await session.execute(stmt)).scalar_one_or_none()


@dataclass(frozen=True, slots=True)
class Streak:
    current: int
    best: int
    read_today: bool


async def streak(session: AsyncSession, user_id: int, today: date) -> Streak:
    """Uzluksiz o‘qish kunlari: bugun yoki kecha bilan tugaydigan ketma-ketlik."""
    days = list(
        (
            await session.execute(
                select(ReadingLog.logged_on)
                .distinct()
                .where(ReadingLog.user_id == user_id, ReadingLog.logged_on <= today)
                .order_by(ReadingLog.logged_on.desc())
                .limit(3_660)
            )
        ).scalars()
    )
    if not days:
        return Streak(0, 0, False)

    best = run = 1
    for newer, older in pairwise(days):
        run = run + 1 if (newer - older).days == 1 else 1
        best = max(best, run)

    current = 0
    if days[0] >= today - timedelta(days=1):
        current = 1
        for newer, older in pairwise(days):
            if (newer - older).days != 1:
                break
            current += 1
    return Streak(current=current, best=max(best, current), read_today=days[0] == today)


async def daily_pages(session: AsyncSession, user_id: int, period: Period) -> list[int]:
    rows = await session.execute(
        select(ReadingLog.logged_on, func.sum(ReadingLog.pages))
        .where(
            ReadingLog.user_id == user_id, ReadingLog.logged_on.between(period.start, period.end)
        )
        .group_by(ReadingLog.logged_on)
    )
    by_day = {day: int(pages) for day, pages in rows.all()}
    return [by_day.get(period.start + timedelta(days=i), 0) for i in range(period.days)]


async def monthly_pages(session: AsyncSession, user_id: int, year: int) -> list[int]:
    month = extract("month", ReadingLog.logged_on)
    rows = await session.execute(
        select(month, func.sum(ReadingLog.pages))
        .where(
            ReadingLog.user_id == user_id,
            ReadingLog.logged_on.between(date(year, 1, 1), date(year, 12, 31)),
        )
        .group_by(month)
    )
    by_month = {int(m): int(pages) for m, pages in rows.all()}
    return [by_month.get(m, 0) for m in range(1, 13)]


@dataclass(frozen=True, slots=True)
class Summary:
    range: StatsRange
    period: Period | None
    pages: int
    minutes: int
    books_finished: int
    reading_days: int
    elapsed_days: int | None
    top_category: str | None
    streak: Streak
    series: Sequence[int]


async def summary(
    session: AsyncSession, user_id: int, stats_range: StatsRange, today: date, tz: ZoneInfo
) -> Summary:
    period = range_period(stats_range, today)
    if stats_range is StatsRange.WEEK and period is not None:
        series: Sequence[int] = await daily_pages(session, user_id, period)
    elif stats_range is StatsRange.MONTH and period is not None:
        series = await daily_pages(session, user_id, period)
    elif stats_range is StatsRange.YEAR:
        series = await monthly_pages(session, user_id, today.year)
    else:
        series = []
    elapsed = None
    if period is not None:
        elapsed = (min(today, period.end) - period.start).days + 1
    return Summary(
        range=stats_range,
        period=period,
        pages=await pages_in(session, user_id, period),
        minutes=await minutes_in(session, user_id, period),
        books_finished=await books_finished_in(session, user_id, period, tz),
        reading_days=await reading_days_in(session, user_id, period),
        elapsed_days=elapsed,
        top_category=await top_category(session, user_id, period),
        streak=await streak(session, user_id, today),
        series=series,
    )


# ───────────────────────────── Maqsad progressi ─────────────────────────────


@dataclass(frozen=True, slots=True)
class GoalProgress:
    goal: ReadingGoal
    period: Period
    current: int
    target: int

    @property
    def percent(self) -> int:
        return min(100, int(self.current * 100 / self.target)) if self.target else 0

    @property
    def done(self) -> bool:
        return self.current >= self.target

    @property
    def key(self) -> str:
        return self.period.key(self.goal.period)


async def goal_progress(
    session: AsyncSession, goal: ReadingGoal, today: date, tz: ZoneInfo
) -> GoalProgress:
    period = period_for(goal.period, today)
    if goal.unit == GoalUnit.BOOKS:
        # Marraga faqat o‘qish dalili bor kitoblar kiradi (ro‘yxatni to‘ldirish emas).
        current = await books_finished_in(session, goal.user_id, period, tz, verified_only=True)
    else:
        current = await pages_in(session, goal.user_id, period)
    return GoalProgress(goal=goal, period=period, current=current, target=goal.target)


@dataclass(frozen=True, slots=True)
class Totals:
    books_finished: int
    pages: int
    minutes: int


async def totals(session: AsyncSession, user_id: int, tz: ZoneInfo) -> Totals:
    return Totals(
        books_finished=await books_finished_in(session, user_id, None, tz),
        pages=await pages_in(session, user_id, None),
        minutes=await minutes_in(session, user_id, None),
    )
