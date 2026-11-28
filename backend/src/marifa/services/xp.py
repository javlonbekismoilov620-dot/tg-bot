"""Tajriba ballari (XP): idempotent ledger va daraja."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from marifa.db.models import User, XpEvent


async def award(session: AsyncSession, user: User, *, amount: int, reason: str, key: str) -> int:
    """XP qo‘shadi; takroriy kalit bo‘lsa 0 qaytaradi."""
    if amount <= 0:
        return 0
    inserted = (
        await session.execute(
            insert(XpEvent)
            .values(user_id=user.id, amount=amount, reason=reason, idempotency_key=key)
            .on_conflict_do_nothing(index_elements=[XpEvent.idempotency_key])
            .returning(XpEvent.id)
        )
    ).scalar_one_or_none()
    if inserted is None:
        return 0
    new_xp = (
        await session.execute(
            update(User).where(User.id == user.id).values(xp=User.xp + amount).returning(User.xp)
        )
    ).scalar_one()
    # Atomar SQL yangilanishi — ORM obyektini “o‘zgargan” deb belgilamasdan sinxronlaymiz.
    set_committed_value(user, "xp", new_xp)
    return amount


async def earned_since(session: AsyncSession, user_id: int, reason: str, since: datetime) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(XpEvent.amount), 0)).where(
            XpEvent.user_id == user_id, XpEvent.reason == reason, XpEvent.created_at >= since
        )
    )
    return int(value or 0)
