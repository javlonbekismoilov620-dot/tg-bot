"""Kitobxonlar reytingi. Faqat “reytingda ishtirok etaman” deb rozilik bergan foydalanuvchilar.

Firibgarlikka qarshi: sahifalar kuniga ko‘pi bilan 1000 tadan hisoblanadi, kitoblar — faqat
o‘qish dalili bor (verified) tugatishlar.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from sqlalchemy import Select, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from marifa.db.models import ReadingLog, Review, ReviewVote, ShelfEntry, ShelfStatus, User
from marifa.services.reading_stats import Period

DAILY_PAGES_CAP = 1_000


class Metric(StrEnum):
    PAGES = "pages"
    BOOKS = "books"
    ACTIVE = "active"  # o‘qilgan kunlar
    REVIEWS = "reviews"  # sharhlarga berilgan “foydali” ovozlar


@dataclass(frozen=True, slots=True)
class Row:
    rank: int
    user: User
    value: int


def _bounds(period: Period, tz: ZoneInfo) -> tuple[datetime, datetime]:
    return (
        datetime.combine(period.start, time.min, tzinfo=tz),
        datetime.combine(period.end + timedelta(days=1), time.min, tzinfo=tz),
    )


def _values(metric: Metric, period: Period, tz: ZoneInfo) -> Select:  # type: ignore[type-arg]
    start, end = _bounds(period, tz)
    if metric is Metric.PAGES:
        daily = (
            select(
                ReadingLog.user_id.label("user_id"),
                func.least(func.sum(ReadingLog.pages), DAILY_PAGES_CAP).label("pages"),
            )
            .where(ReadingLog.logged_on.between(period.start, period.end))
            .group_by(ReadingLog.user_id, ReadingLog.logged_on)
            .subquery()
        )
        return select(daily.c.user_id, func.sum(daily.c.pages).label("value")).group_by(
            daily.c.user_id
        )
    if metric is Metric.BOOKS:
        return (
            select(ShelfEntry.user_id, func.count(ShelfEntry.id).label("value"))
            .where(
                ShelfEntry.status == ShelfStatus.FINISHED,
                ShelfEntry.verified,
                ShelfEntry.finished_at >= start,
                ShelfEntry.finished_at < end,
            )
            .group_by(ShelfEntry.user_id)
        )
    if metric is Metric.ACTIVE:
        return (
            select(ReadingLog.user_id, func.count(distinct(ReadingLog.logged_on)).label("value"))
            .where(ReadingLog.logged_on.between(period.start, period.end))
            .group_by(ReadingLog.user_id)
        )
    return (
        select(Review.user_id, func.count(ReviewVote.user_id).label("value"))
        .join(ReviewVote, ReviewVote.review_id == Review.id)
        .where(ReviewVote.created_at >= start, ReviewVote.created_at < end)
        .group_by(Review.user_id)
    )


def _ranked(metric: Metric, period: Period, tz: ZoneInfo):  # type: ignore[no-untyped-def]
    values = _values(metric, period, tz).subquery()
    return (
        select(
            User,
            values.c.value,
            func.rank().over(order_by=values.c.value.desc()).label("rank"),
        )
        .join(values, values.c.user_id == User.id)
        .where(
            User.show_in_leaderboard,
            User.is_profile_public,
            User.is_blocked.is_(False),
            values.c.value > 0,
        )
        .subquery()
    )


async def top(
    session: AsyncSession, metric: Metric, period: Period, tz: ZoneInfo, *, limit: int = 10
) -> list[Row]:
    ranked = _ranked(metric, period, tz)
    user_alias = aliased(User, ranked)
    rows = await session.execute(
        select(user_alias, ranked.c.value, ranked.c.rank)
        .order_by(ranked.c.rank, ranked.c.value.desc(), user_alias.id)
        .limit(limit)
    )
    return [Row(rank=rank, user=user, value=int(value)) for user, value, rank in rows.all()]


async def position(
    session: AsyncSession, user_id: int, metric: Metric, period: Period, tz: ZoneInfo
) -> Row | None:
    ranked = _ranked(metric, period, tz)
    user_alias = aliased(User, ranked)
    row = (
        await session.execute(
            select(user_alias, ranked.c.value, ranked.c.rank).where(user_alias.id == user_id)
        )
    ).one_or_none()
    if row is None:
        return None
    user, value, rank = row
    return Row(rank=rank, user=user, value=int(value))
