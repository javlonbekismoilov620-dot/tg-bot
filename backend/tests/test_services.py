"""Servislar haqiqiy PostgreSQL’da: tanga ledgeri, foydalanuvchilar, onboarding, maxfiylik."""

from __future__ import annotations

import asyncio

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from marifa.config import Settings
from marifa.core.economy import SIGNUP_BONUS
from marifa.core.enums import AuditAction, CoinReason, GoalPeriod, GoalUnit, UserRole
from marifa.core.goals import PRESETS_BY_CODE, GoalSpec
from marifa.db.base import Base
from marifa.db.models import (
    AccountTombstone,
    AuditLog,
    Category,
    CoinTransaction,
    ReadingGoal,
    User,
    UserFavoriteCategory,
)
from marifa.services import coins, goals, users
from marifa.services.exceptions import (
    AlreadyOnboardedError,
    InsufficientCoinsError,
    InvalidInputError,
)
from marifa.services.onboarding import OnboardingData, complete_onboarding
from marifa.services.users import TelegramProfile, sync_telegram_user


async def make_user(session: AsyncSession, telegram_id: int = 1001, **kwargs) -> User:  # type: ignore[no-untyped-def]
    result = await sync_telegram_user(
        session, TelegramProfile(telegram_id=telegram_id, first_name="Javlonbek", **kwargs)
    )
    await session.commit()
    return result.user


async def category_ids(session: AsyncSession, n: int) -> list[int]:
    rows = await session.execute(select(Category.id).order_by(Category.sort_order).limit(n))
    return list(rows.scalars())


# ───────────────────────────── Migratsiyalar ─────────────────────────────


async def test_migrations_match_models(engine: AsyncEngine) -> None:
    def diff(sync_conn):  # type: ignore[no-untyped-def]
        context = MigrationContext.configure(sync_conn, opts={"compare_type": True})
        return compare_metadata(context, Base.metadata)

    async with engine.connect() as conn:
        assert await conn.run_sync(diff) == []


async def test_default_categories_are_seeded(session: AsyncSession) -> None:
    names = (await session.execute(select(Category.name).order_by(Category.sort_order))).scalars()
    assert list(names)[:3] == ["Badiiy adabiyot", "O‘zbek adabiyoti", "Jahon adabiyoti"]
    assert await session.scalar(select(func.count(Category.id))) == 11


# ───────────────────────────── Foydalanuvchilar ─────────────────────────────


async def test_sync_creates_then_updates(session: AsyncSession) -> None:
    first = await sync_telegram_user(
        session, TelegramProfile(telegram_id=5, first_name="Ali", username="old")
    )
    assert first.created
    second = await sync_telegram_user(
        session, TelegramProfile(telegram_id=5, first_name="Ali", username="new")
    )
    assert not second.created
    assert second.user.id == first.user.id
    assert second.user.username == "new"
    assert second.user.role == UserRole.USER


async def test_admin_ids_bootstrap_superadmin_with_audit(session: AsyncSession) -> None:
    result = await sync_telegram_user(
        session, TelegramProfile(telegram_id=77, first_name="Admin"), admin_ids=[77]
    )
    assert result.user.role == UserRole.SUPERADMIN
    entry = (await session.execute(select(AuditLog))).scalar_one()
    assert entry.action == AuditAction.ROLE_GRANTED
    # Takroriy sinxronizatsiya qayta audit yozmaydi
    await sync_telegram_user(
        session, TelegramProfile(telegram_id=77, first_name="Admin"), admin_ids=[77]
    )
    assert await session.scalar(select(func.count(AuditLog.id))) == 1


async def test_favorite_categories_validation(session: AsyncSession) -> None:
    user = await make_user(session)
    ids = await category_ids(session, 6)
    with pytest.raises(InvalidInputError):
        await users.set_favorite_categories(session, user, [])
    with pytest.raises(InvalidInputError):
        await users.set_favorite_categories(session, user, ids)  # 6 > 5
    with pytest.raises(InvalidInputError):
        await users.set_favorite_categories(session, user, [ids[0], 999_999])
    await users.set_favorite_categories(session, user, ids[:2])
    await users.set_favorite_categories(session, user, ids[2:4])
    assert sorted(await users.favorite_category_ids(session, user.id)) == sorted(ids[2:4])


async def test_privacy_rules(session: AsyncSession) -> None:
    user = await make_user(session)
    with pytest.raises(InvalidInputError):
        await users.set_privacy(session, user, show_in_leaderboard=True)
    await users.set_privacy(session, user, profile_public=True, show_in_leaderboard=True)
    assert user.show_in_leaderboard
    await users.set_privacy(session, user, profile_public=False)
    assert not user.is_profile_public and not user.show_in_leaderboard


async def test_main_goal_replaces_previous(session: AsyncSession) -> None:
    user = await make_user(session)
    await goals.set_main_goal(session, user.id, PRESETS_BY_CODE["year_12_books"].spec)
    await goals.set_main_goal(session, user.id, GoalSpec(GoalPeriod.MONTH, GoalUnit.PAGES, 800))
    active = await goals.get_active_goal(session, user.id)
    assert active is not None and active.target == 800
    total = await session.scalar(select(func.count(ReadingGoal.id)))
    assert total == 2  # tarix saqlanadi
    await goals.clear_goal(session, user.id)
    assert await goals.get_active_goal(session, user.id) is None


async def test_partial_unique_index_blocks_duplicate_active_goals(session: AsyncSession) -> None:
    user = await make_user(session)
    session.add_all(
        [
            ReadingGoal(user_id=user.id, period="year", unit="books", target=10),
            ReadingGoal(user_id=user.id, period="year", unit="books", target=20),
        ]
    )
    with pytest.raises(IntegrityError):
        await session.flush()


# ───────────────────────────── Tanga ledgeri ─────────────────────────────


async def test_credit_is_idempotent(session: AsyncSession) -> None:
    user = await make_user(session)
    tx = await coins.apply_transaction(
        session, user_id=user.id, amount=50, reason=CoinReason.SIGNUP_BONUS, idempotency_key="k1"
    )
    assert tx is not None and tx.balance_after == 50
    again = await coins.apply_transaction(
        session, user_id=user.id, amount=50, reason=CoinReason.SIGNUP_BONUS, idempotency_key="k1"
    )
    assert again is None
    assert user.coin_balance == 50
    assert await session.scalar(select(func.count(CoinTransaction.id))) == 1


async def test_balance_never_goes_negative(session: AsyncSession) -> None:
    user = await make_user(session)
    with pytest.raises(InsufficientCoinsError):
        await coins.apply_transaction(
            session, user_id=user.id, amount=-1, reason=CoinReason.PURCHASE, idempotency_key="p1"
        )
    with pytest.raises(InvalidInputError):
        await coins.apply_transaction(
            session, user_id=user.id, amount=0, reason=CoinReason.PURCHASE, idempotency_key="p2"
        )


async def test_concurrent_duplicate_rewards_are_applied_once(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    async with sessionmaker() as setup:
        user = await make_user(setup)

    async def reward() -> bool:
        async with sessionmaker() as s:
            tx = await coins.apply_transaction(
                s,
                user_id=user.id,
                amount=30,
                reason=CoinReason.BOOK_FINISHED,
                idempotency_key="book:1:finished",
            )
            await s.commit()
            return tx is not None

    results = await asyncio.gather(*(reward() for _ in range(5)))
    assert sum(results) == 1
    async with sessionmaker() as check:
        fresh = await check.get_one(User, user.id)
        assert fresh.coin_balance == 30


async def test_admin_adjustment_is_audited_and_limited(session: AsyncSession) -> None:
    admin = await make_user(session, telegram_id=1)
    target = await make_user(session, telegram_id=2)
    tx = await coins.admin_adjust(
        session, actor=admin, user_id=target.id, amount=100, note="Tanlov g‘olibi", request_id="r1"
    )
    assert tx is not None and tx.actor_id == admin.id
    log = (await session.execute(select(AuditLog))).scalar_one()
    assert log.action == AuditAction.COINS_ADJUSTED and log.meta["amount"] == 100
    with pytest.raises(InvalidInputError):
        await coins.admin_adjust(
            session, actor=admin, user_id=target.id, amount=10**6, note="x", request_id="r2"
        )
    with pytest.raises(InvalidInputError):
        await coins.admin_adjust(
            session, actor=admin, user_id=target.id, amount=5, note="  ", request_id="r3"
        )


# ───────────────────────────── Onboarding ─────────────────────────────


async def _onboarding_data(session: AsyncSession) -> OnboardingData:
    return OnboardingData(
        display_name="Javlonbek",
        interests=["knowledge", "relax"],
        category_ids=await category_ids(session, 2),
        goal=PRESETS_BY_CODE["year_12_books"].spec,
        profile_public=True,
    )


async def test_complete_onboarding(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session)
    result = await complete_onboarding(
        session,
        user.id,
        await _onboarding_data(session),
        secret_key=settings.secret_key.get_secret_value(),
    )
    await session.commit()
    assert result.bonus_awarded == SIGNUP_BONUS
    assert result.user.is_onboarded and result.user.display_name == "Javlonbek"
    assert result.user.coin_balance == SIGNUP_BONUS
    assert result.user.is_profile_public and result.user.show_in_leaderboard

    with pytest.raises(AlreadyOnboardedError):
        await complete_onboarding(
            session,
            user.id,
            await _onboarding_data(session),
            secret_key=settings.secret_key.get_secret_value(),
        )


async def test_invalid_onboarding_data_is_rejected(
    session: AsyncSession, settings: Settings
) -> None:
    user = await make_user(session)
    data = await _onboarding_data(session)
    data.interests = ["hacking"]
    with pytest.raises(InvalidInputError):
        await complete_onboarding(
            session, user.id, data, secret_key=settings.secret_key.get_secret_value()
        )


async def test_account_deletion_cascades_and_blocks_bonus_farming(
    session: AsyncSession, settings: Settings
) -> None:
    secret = settings.secret_key.get_secret_value()
    user = await make_user(session, telegram_id=4242)
    await complete_onboarding(session, user.id, await _onboarding_data(session), secret_key=secret)
    await session.commit()

    await users.delete_account(session, user, secret_key=secret)
    await session.commit()
    for model in (User, CoinTransaction, ReadingGoal, UserFavoriteCategory):
        assert await session.scalar(select(func.count()).select_from(model)) == 0
    tombstone = (await session.execute(select(AccountTombstone))).scalar_one()
    assert "4242" not in tombstone.telegram_id_hash

    again = await make_user(session, telegram_id=4242)
    result = await complete_onboarding(
        session, again.id, await _onboarding_data(session), secret_key=secret
    )
    assert result.bonus_awarded == 0
    assert result.user.coin_balance == 0


async def test_returning_user_does_not_burn_identity_values(session: AsyncSession) -> None:
    first = await make_user(session, telegram_id=10)
    for _ in range(3):
        await sync_telegram_user(session, TelegramProfile(telegram_id=10, first_name="Javlonbek"))
    second = await make_user(session, telegram_id=11)
    assert second.id == first.id + 1
