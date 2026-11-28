"""Yutuqlar: ko‘rsatkichlarni hisoblash va ochish."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.achievements import ACHIEVEMENTS, Achievement, Metric
from marifa.db.models import GoalCompletion, ReadingLog, ShelfEntry, ShelfStatus, UserAchievement
from marifa.services import reading_stats


async def metrics(session: AsyncSession, user_id: int, today: date) -> dict[Metric, int]:
    verified = await session.scalar(
        select(func.count(ShelfEntry.id)).where(
            ShelfEntry.user_id == user_id,
            ShelfEntry.status == ShelfStatus.FINISHED,
            ShelfEntry.verified,
        )
    )
    pages = await session.scalar(
        select(func.coalesce(func.sum(ReadingLog.pages), 0)).where(ReadingLog.user_id == user_id)
    )
    yearly = await session.scalar(
        select(func.count(GoalCompletion.id)).where(
            GoalCompletion.user_id == user_id, GoalCompletion.period == "year"
        )
    )
    streak = await reading_stats.streak(session, user_id, today)
    return {
        Metric.VERIFIED_BOOKS: int(verified or 0),
        Metric.TOTAL_PAGES: int(pages or 0),
        Metric.STREAK: streak.best,
        Metric.REVIEWS: await _reviews(session, user_id),
        Metric.YEARLY_GOALS: int(yearly or 0),
    }


async def _reviews(session: AsyncSession, user_id: int) -> int:
    # Ommaviy sharhlar jadvali Sprint 5’da qo‘shiladi; mavjud bo‘lsa — hisoblaymiz.
    try:
        from marifa.db.models.community import Review
    except ImportError:
        return 0
    value = await session.scalar(
        select(func.count(Review.id)).where(Review.user_id == user_id, Review.is_visible)
    )
    return int(value or 0)


async def unlocked(session: AsyncSession, user_id: int) -> dict[str, datetime]:
    rows = await session.execute(
        select(UserAchievement.code, UserAchievement.unlocked_at).where(
            UserAchievement.user_id == user_id
        )
    )
    return {code: at for code, at in rows.all()}


async def unlock_new(session: AsyncSession, user_id: int, today: date) -> list[Achievement]:
    """Shartlari bajarilgan, ammo hali ochilmagan yutuqlarni ochadi (poygaga chidamli)."""
    have = await unlocked(session, user_id)
    values = await metrics(session, user_id, today)
    new: list[Achievement] = []
    for achievement in ACHIEVEMENTS:
        if achievement.code in have or values[achievement.metric] < achievement.threshold:
            continue
        inserted = (
            await session.execute(
                insert(UserAchievement)
                .values(user_id=user_id, code=achievement.code)
                .on_conflict_do_nothing()
                .returning(UserAchievement.code)
            )
        ).scalar_one_or_none()
        if inserted:
            new.append(achievement)
    return new


@dataclass(frozen=True, slots=True)
class AchievementState:
    achievement: Achievement
    unlocked_at: datetime | None
    progress: int

    @property
    def is_unlocked(self) -> bool:
        return self.unlocked_at is not None


async def overview(session: AsyncSession, user_id: int, today: date) -> Sequence[AchievementState]:
    have = await unlocked(session, user_id)
    values = await metrics(session, user_id, today)
    return [
        AchievementState(
            achievement=a,
            unlocked_at=have.get(a.code),
            progress=min(values[a.metric], a.threshold),
        )
        for a in ACHIEVEMENTS
    ]
