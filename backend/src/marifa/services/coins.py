"""Kitob tangalari ledgeri.

Barcha balans o‘zgarishlari faqat shu modul orqali o‘tadi:
1. Foydalanuvchi qatori `SELECT ... FOR UPDATE` bilan qulflanadi (poyga holatlariga qarshi).
2. Tranzaksiya `idempotency_key` bilan yoziladi — takror bo‘lsa, hech narsa o‘zgarmaydi.
3. Balans keshi yangilanadi; DB CHECK constraint manfiy balansga yo‘l qo‘ymaydi.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.economy import ADMIN_MAX_ADJUSTMENT, CAPPED_REASONS, DAILY_EARN_CAP
from marifa.core.enums import AuditAction, CoinReason
from marifa.db.models import CoinTransaction, User
from marifa.services import audit
from marifa.services.exceptions import InsufficientCoinsError, InvalidInputError, UserNotFoundError


async def apply_transaction(
    session: AsyncSession,
    *,
    user_id: int,
    amount: int,
    reason: CoinReason,
    idempotency_key: str,
    description: str | None = None,
    meta: dict[str, Any] | None = None,
    actor_id: int | None = None,
) -> CoinTransaction | None:
    """Balansni o‘zgartiradi. Takroriy kalit bo‘lsa `None` qaytaradi (hech narsa o‘zgarmaydi)."""
    if amount == 0:
        raise InvalidInputError("amount must be non-zero")

    # `populate_existing` qatorni bazadan qayta o‘qiydi — undan oldin sessiyadagi saqlanmagan
    # o‘zgarishlarni yozib qo‘yamiz, aks holda ular jimgina yo‘qolib ketadi.
    await session.flush()
    user = (
        await session.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if user is None:
        raise UserNotFoundError(str(user_id))

    new_balance = user.coin_balance + amount
    if new_balance < 0:
        raise InsufficientCoinsError(balance=user.coin_balance, required=-amount)

    inserted_id = (
        await session.execute(
            insert(CoinTransaction)
            .values(
                user_id=user_id,
                amount=amount,
                balance_after=new_balance,
                reason=reason.value,
                idempotency_key=idempotency_key,
                description=description,
                meta=meta or {},
                actor_id=actor_id,
            )
            .on_conflict_do_nothing(index_elements=[CoinTransaction.idempotency_key])
            .returning(CoinTransaction.id)
        )
    ).scalar_one_or_none()
    if inserted_id is None:
        return None

    user.coin_balance = new_balance
    await session.flush()
    return await session.get_one(CoinTransaction, inserted_id)


async def earned_since(
    session: AsyncSession, user_id: int, reasons: frozenset[CoinReason], since: datetime
) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.user_id == user_id,
            CoinTransaction.amount > 0,
            CoinTransaction.reason.in_([r.value for r in reasons]),
            CoinTransaction.created_at >= since,
        )
    )
    return int(value or 0)


@dataclass(frozen=True, slots=True)
class Award:
    amount: int  # haqiqatda berilgan miqdor (chegara tufayli kamroq bo‘lishi mumkin)
    capped: bool  # kunlik chegaraga yetildi


async def reward(
    session: AsyncSession,
    *,
    user_id: int,
    amount: int,
    reason: CoinReason,
    idempotency_key: str,
    day_start: datetime,
    description: str | None = None,
) -> Award | None:
    """Faollik mukofoti: kunlik chegarani hisobga oladi. Takroriy kalit — `None`."""
    capped = False
    if reason in CAPPED_REASONS:
        remaining = DAILY_EARN_CAP - await earned_since(session, user_id, CAPPED_REASONS, day_start)
        if remaining <= 0:
            return Award(amount=0, capped=True)
        if amount > remaining:
            amount, capped = remaining, True
    tx = await apply_transaction(
        session,
        user_id=user_id,
        amount=amount,
        reason=reason,
        idempotency_key=idempotency_key,
        description=description,
    )
    if tx is None:
        return None
    return Award(amount=tx.amount, capped=capped)


async def admin_adjust(
    session: AsyncSession,
    *,
    actor: User,
    user_id: int,
    amount: int,
    note: str,
    request_id: str,
) -> CoinTransaction | None:
    """Admin tomonidan tanga qo‘shish/ayirish. Har doim audit jurnaliga yoziladi."""
    if abs(amount) > ADMIN_MAX_ADJUSTMENT:
        raise InvalidInputError("adjustment exceeds limit")
    if not note.strip():
        raise InvalidInputError("note is required")

    tx = await apply_transaction(
        session,
        user_id=user_id,
        amount=amount,
        reason=CoinReason.ADMIN_ADJUSTMENT,
        idempotency_key=f"admin:{actor.id}:{request_id}",
        description=note.strip()[:255],
        actor_id=actor.id,
    )
    if tx is not None:
        await audit.record(
            session,
            AuditAction.COINS_ADJUSTED,
            actor_id=actor.id,
            target_type="user",
            target_id=user_id,
            meta={"amount": amount, "note": note.strip()[:255], "transaction_id": tx.id},
        )
    return tx


async def recent_transactions(
    session: AsyncSession, user_id: int, limit: int = 10
) -> Sequence[CoinTransaction]:
    result = await session.execute(
        select(CoinTransaction)
        .where(CoinTransaction.user_id == user_id)
        .order_by(CoinTransaction.created_at.desc(), CoinTransaction.id.desc())
        .limit(limit)
    )
    return result.scalars().all()


async def total_issued(session: AsyncSession) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(CoinTransaction.amount > 0)
    )
    return int(value or 0)
