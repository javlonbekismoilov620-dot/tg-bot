"""Onboarding’ni bitta atomar tranzaksiyada yakunlash."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.economy import SIGNUP_BONUS, signup_bonus_key
from marifa.core.enums import CoinReason
from marifa.core.goals import GoalSpec
from marifa.core.timeutils import utcnow
from marifa.db.models import User
from marifa.services import coins, goals, users
from marifa.services.exceptions import AlreadyOnboardedError


@dataclass(slots=True)
class OnboardingData:
    display_name: str
    interests: list[str]
    category_ids: list[int]
    goal: GoalSpec | None
    profile_public: bool


@dataclass(frozen=True, slots=True)
class OnboardingResult:
    user: User
    bonus_awarded: int


async def complete_onboarding(
    session: AsyncSession,
    user_id: int,
    data: OnboardingData,
    *,
    secret_key: str,
) -> OnboardingResult:
    # Qatorni qulflaymiz: “Yakunlash” tugmasi ikki marta bosilsa ham bonus bir marta beriladi.
    await session.flush()  # populate_existing saqlanmagan o‘zgarishlarni o‘chirib yubormasin
    user = (
        await session.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one()
    if user.is_onboarded:
        raise AlreadyOnboardedError(str(user_id))

    await users.set_display_name(session, user, data.display_name)
    await users.set_interests(session, user, data.interests)
    await users.set_favorite_categories(session, user, data.category_ids)
    await users.set_privacy(
        session,
        user,
        profile_public=data.profile_public,
        show_in_leaderboard=data.profile_public,
    )
    if data.goal is not None:
        await goals.set_main_goal(session, user.id, data.goal)

    user.onboarded_at = utcnow()

    bonus = 0
    if not await users.is_returning_account(session, user.telegram_id, secret_key):
        tx = await coins.apply_transaction(
            session,
            user_id=user.id,
            amount=SIGNUP_BONUS,
            reason=CoinReason.SIGNUP_BONUS,
            idempotency_key=signup_bonus_key(user.telegram_id),
            description="Ro‘yxatdan o‘tish bonusi",
        )
        bonus = tx.amount if tx else 0

    await session.flush()
    return OnboardingResult(user=user, bonus_awarded=bonus)
