"""Kitobxonlik maqsadlari."""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.goals import GoalSpec
from marifa.core.timeutils import utcnow
from marifa.db.models import ReadingGoal
from marifa.services.exceptions import InvalidInputError


async def get_active_goal(session: AsyncSession, user_id: int) -> ReadingGoal | None:
    """Foydalanuvchining asosiy (eng so‘nggi faol) maqsadi."""
    result = await session.execute(
        select(ReadingGoal)
        .where(ReadingGoal.user_id == user_id, ReadingGoal.is_active)
        .order_by(ReadingGoal.created_at.desc(), ReadingGoal.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


#: Bir vaqtda faol marralar soni chegarasi.
MAX_ACTIVE_GOALS = 5


async def set_main_goal(session: AsyncSession, user_id: int, spec: GoalSpec) -> ReadingGoal:
    """Marra qo‘shadi. Xuddi shu davr va birlikdagi faol marra almashtiriladi (tarix saqlanadi).

    Turli davrlardagi marralar parallel ishlaydi: masalan, «Kuniga 20 sahifa» va «Yiliga 12 kitob».
    """
    await session.execute(
        update(ReadingGoal)
        .where(
            ReadingGoal.user_id == user_id,
            ReadingGoal.is_active,
            ReadingGoal.period == spec.period.value,
            ReadingGoal.unit == spec.unit.value,
        )
        .values(is_active=False, archived_at=utcnow())
    )
    active = await session.scalar(
        select(func.count(ReadingGoal.id)).where(
            ReadingGoal.user_id == user_id, ReadingGoal.is_active
        )
    )
    if (active or 0) >= MAX_ACTIVE_GOALS:
        raise InvalidInputError("too many active goals")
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


async def archive_goal(session: AsyncSession, user_id: int, goal_id: int) -> bool:
    result = await session.execute(
        update(ReadingGoal)
        .where(ReadingGoal.id == goal_id, ReadingGoal.user_id == user_id, ReadingGoal.is_active)
        .values(is_active=False, archived_at=utcnow())
    )
    await session.flush()
    return bool(result.rowcount)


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
