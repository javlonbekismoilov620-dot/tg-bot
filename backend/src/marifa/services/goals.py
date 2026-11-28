"""Kitobxonlik maqsadlari."""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.goals import GoalSpec
from marifa.core.timeutils import utcnow
from marifa.db.models import ReadingGoal


async def get_active_goal(session: AsyncSession, user_id: int) -> ReadingGoal | None:
    """Foydalanuvchining asosiy (eng so‘nggi faol) maqsadi."""
    result = await session.execute(
        select(ReadingGoal)
        .where(ReadingGoal.user_id == user_id, ReadingGoal.is_active)
        .order_by(ReadingGoal.created_at.desc(), ReadingGoal.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def set_main_goal(session: AsyncSession, user_id: int, spec: GoalSpec) -> ReadingGoal:
    """Asosiy maqsadni o‘rnatadi: avvalgi faol maqsadlar arxivlanadi (tarix saqlanadi).

    Sprint 4’da “Marralarim” bo‘limi bir nechta parallel maqsadni qo‘llab-quvvatlaydi;
    DB darajasidagi partial unique index bunga allaqachon tayyor.
    """
    await session.execute(
        update(ReadingGoal)
        .where(ReadingGoal.user_id == user_id, ReadingGoal.is_active)
        .values(is_active=False, archived_at=utcnow())
    )
    goal = ReadingGoal(
        user_id=user_id,
        period=spec.period.value,
        unit=spec.unit.value,
        target=spec.target,
        preset_code=spec.preset_code,
    )
    session.add(goal)
    await session.flush()
    return goal


async def clear_goal(session: AsyncSession, user_id: int) -> None:
    await session.execute(
        update(ReadingGoal)
        .where(ReadingGoal.user_id == user_id, ReadingGoal.is_active)
        .values(is_active=False, archived_at=utcnow())
    )
    await session.flush()


async def list_active(session: AsyncSession, user_id: int) -> list[ReadingGoal]:
    """Barcha faol maqsadlar: avval kunlik, keyin haftalik, oylik, yillik."""
    order = {"day": 0, "week": 1, "month": 2, "year": 3}
    result = await session.execute(
        select(ReadingGoal).where(ReadingGoal.user_id == user_id, ReadingGoal.is_active)
    )
    return sorted(result.scalars().all(), key=lambda g: (order.get(g.period, 9), g.unit, g.id))
