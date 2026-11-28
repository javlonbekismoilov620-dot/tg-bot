"""Do‘stlarni taklif qilish. Mukofot — taklif qilingan do‘st birinchi marta o‘qishni qayd etganda
(ro‘yxatdan o‘tishning o‘zi emas — soxta hisoblarga qarshi), oyiga ko‘pi bilan 10 ta."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.economy import REFERRAL_COINS, REFERRAL_MONTHLY_LIMIT
from marifa.core.enums import CoinReason
from marifa.core.timeutils import utcnow
from marifa.db.models import CoinTransaction, User
from marifa.services import coins

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAYLOAD_PREFIX = "ref_"


async def ensure_code(session: AsyncSession, user: User) -> str:
    while user.referral_code is None:
        code = "".join(secrets.choice(_ALPHABET) for _ in range(8))
        taken = await session.scalar(select(func.count()).where(User.referral_code == code))
        if not taken:
            user.referral_code = code
            await session.flush()
    return user.referral_code


async def attach(session: AsyncSession, user: User, payload: str | None) -> bool:
    """Yangi foydalanuvchini taklif qilgan kitobxonga bog‘laydi (faqat birinchi kirishda)."""
    if not payload or not payload.startswith(PAYLOAD_PREFIX) or user.referred_by_id:
        return False
    code = payload.removeprefix(PAYLOAD_PREFIX).upper()[:16]
    inviter = (
        await session.execute(select(User).where(User.referral_code == code))
    ).scalar_one_or_none()
    if inviter is None or inviter.id == user.id:
        return False
    user.referred_by_id = inviter.id
    await session.flush()
    return True


async def maybe_reward(session: AsyncSession, referee: User) -> int:
    """Taklif qilgan kitobxonga mukofot (bir marta, oylik chegara bilan). Berilgan tanga."""
    if referee.referred_by_id is None or referee.referral_rewarded_at is not None:
        return 0
    referee.referral_rewarded_at = utcnow()
    now = utcnow()
    month_start = datetime(now.year, now.month, 1, tzinfo=now.tzinfo)
    this_month = await session.scalar(
        select(func.count(CoinTransaction.id)).where(
            CoinTransaction.user_id == referee.referred_by_id,
            CoinTransaction.reason == CoinReason.REFERRAL.value,
            CoinTransaction.created_at >= month_start,
        )
    )
    if (this_month or 0) >= REFERRAL_MONTHLY_LIMIT:
        await session.flush()
        return 0
    tx = await coins.apply_transaction(
        session,
        user_id=referee.referred_by_id,
        amount=REFERRAL_COINS,
        reason=CoinReason.REFERRAL,
        idempotency_key=f"referral:{referee.id}",
        description="Taklif qilingan do‘st kitob o‘qishni boshladi",
    )
    await session.flush()
    return tx.amount if tx else 0


@dataclass(frozen=True, slots=True)
class ReferralStats:
    invited: int
    active: int
    earned: int


async def stats(session: AsyncSession, user_id: int) -> ReferralStats:
    row = (
        await session.execute(
            select(
                func.count(User.id),
                func.count(User.referral_rewarded_at),
            ).where(User.referred_by_id == user_id)
        )
    ).one()
    earned = await session.scalar(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.user_id == user_id, CoinTransaction.reason == CoinReason.REFERRAL.value
        )
    )
    return ReferralStats(invited=row[0], active=row[1], earned=int(earned or 0))
