"""Foydalanuvchilar bilan ishlash: ro‘yxatga olish, profil, maxfiylik, hisobni o‘chirish."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from marifa.core.catalog import MAX_FAVORITE_CATEGORIES, MIN_FAVORITE_CATEGORIES
from marifa.core.enums import AuditAction, ReadingInterest, UserRole
from marifa.core.security import telegram_id_fingerprint
from marifa.core.timeutils import utcnow
from marifa.core.validation import normalize_display_name
from marifa.db.models import AccountTombstone, Category, User, UserFavoriteCategory
from marifa.services import audit
from marifa.services.exceptions import InvalidInputError

#: `last_seen_at`ni har bir xabarda emas, shu oraliqda bir marta yangilaymiz.
LAST_SEEN_RESOLUTION = timedelta(minutes=5)


@dataclass(frozen=True, slots=True)
class TelegramProfile:
    telegram_id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    language_code: str | None = None


@dataclass(frozen=True, slots=True)
class SyncResult:
    user: User
    created: bool


async def sync_telegram_user(
    session: AsyncSession,
    profile: TelegramProfile,
    *,
    admin_ids: Iterable[int] = (),
) -> SyncResult:
    """Foydalanuvchini Telegram ma’lumotlari bo‘yicha topadi yoki yaratadi (poygaga chidamli).

    Odatiy holatda bitta SELECT. INSERT faqat yangi foydalanuvchi uchun bajariladi
    (`ON CONFLICT` — bir vaqtda kelgan ikki so‘rovdan faqat bittasi yozadi).
    """
    first_name = (profile.first_name or "").strip()[:64] or "Kitobxon"
    by_telegram_id = select(User).where(User.telegram_id == profile.telegram_id)

    created = False
    user = (await session.execute(by_telegram_id)).scalar_one_or_none()
    if user is None:
        inserted_id = (
            await session.execute(
                insert(User)
                .values(
                    telegram_id=profile.telegram_id,
                    first_name=first_name,
                    last_name=(profile.last_name or None) and profile.last_name[:64],
                    username=profile.username,
                    language_code=profile.language_code,
                    last_seen_at=utcnow(),
                )
                .on_conflict_do_nothing(index_elements=[User.telegram_id])
                .returning(User.id)
            )
        ).scalar_one_or_none()
        created = inserted_id is not None
        user = (await session.execute(by_telegram_id)).scalar_one()

    if not created:
        _refresh_profile(user, profile, first_name)

    if profile.telegram_id in set(admin_ids) and user.role != UserRole.SUPERADMIN:
        previous = user.role
        user.role = UserRole.SUPERADMIN.value
        await audit.record(
            session,
            AuditAction.ROLE_GRANTED,
            target_type="user",
            target_id=user.id,
            meta={"from": previous, "to": user.role, "source": "ADMIN_IDS"},
        )

    await session.flush()
    return SyncResult(user=user, created=created)


def _refresh_profile(user: User, profile: TelegramProfile, first_name: str) -> None:
    now = utcnow()
    if user.first_name != first_name:
        user.first_name = first_name
    last_name = (profile.last_name or None) and profile.last_name[:64]
    if user.last_name != last_name:
        user.last_name = last_name
    if user.username != profile.username:
        user.username = profile.username
    if profile.language_code and user.language_code != profile.language_code:
        user.language_code = profile.language_code
    if user.last_seen_at is None or now - user.last_seen_at >= LAST_SEEN_RESOLUTION:
        user.last_seen_at = now


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def load_with_favorites(session: AsyncSession, user_id: int) -> User:
    await session.flush()  # populate_existing saqlanmagan o‘zgarishlarni o‘chirib yubormasin
    result = await session.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.favorite_categories))
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


async def list_active_categories(session: AsyncSession) -> Sequence[Category]:
    result = await session.execute(
        select(Category).where(Category.is_active).order_by(Category.sort_order, Category.id)
    )
    return result.scalars().all()


async def favorite_category_ids(session: AsyncSession, user_id: int) -> list[int]:
    result = await session.execute(
        select(UserFavoriteCategory.category_id).where(UserFavoriteCategory.user_id == user_id)
    )
    return list(result.scalars().all())


def validate_interests(values: Iterable[str]) -> list[str]:
    allowed = {item.value for item in ReadingInterest}
    unique = list(dict.fromkeys(values))
    if not unique or any(value not in allowed for value in unique):
        raise InvalidInputError("invalid interests")
    return unique


async def set_display_name(session: AsyncSession, user: User, raw_name: str) -> str:
    name = normalize_display_name(raw_name)
    if name is None:
        raise InvalidInputError("invalid display name")
    user.display_name = name
    await session.flush()
    return name


async def set_interests(session: AsyncSession, user: User, values: Iterable[str]) -> list[str]:
    user.interests = validate_interests(values)
    await session.flush()
    return user.interests


async def set_favorite_categories(
    session: AsyncSession, user: User, category_ids: Iterable[int]
) -> list[int]:
    ids = list(dict.fromkeys(category_ids))
    if not MIN_FAVORITE_CATEGORIES <= len(ids) <= MAX_FAVORITE_CATEGORIES:
        raise InvalidInputError("invalid number of categories")
    valid = set(
        (await session.execute(select(Category.id).where(Category.id.in_(ids), Category.is_active)))
        .scalars()
        .all()
    )
    if valid != set(ids):
        raise InvalidInputError("unknown category")

    await session.execute(
        delete(UserFavoriteCategory).where(UserFavoriteCategory.user_id == user.id)
    )
    session.add_all(UserFavoriteCategory(user_id=user.id, category_id=cid) for cid in ids)
    await session.flush()
    return ids


async def set_privacy(
    session: AsyncSession,
    user: User,
    *,
    profile_public: bool | None = None,
    show_in_leaderboard: bool | None = None,
) -> None:
    if profile_public is not None:
        user.is_profile_public = profile_public
        if not profile_public:
            # Yopiq profil reytingda ham ko‘rinmaydi.
            user.show_in_leaderboard = False
    if show_in_leaderboard is not None:
        if show_in_leaderboard and not user.is_profile_public:
            raise InvalidInputError("leaderboard requires a public profile")
        user.show_in_leaderboard = show_in_leaderboard
    await session.flush()


async def is_returning_account(session: AsyncSession, telegram_id: int, secret_key: str) -> bool:
    fingerprint = telegram_id_fingerprint(telegram_id, secret_key)
    found = await session.scalar(
        select(AccountTombstone.id).where(AccountTombstone.telegram_id_hash == fingerprint)
    )
    return found is not None


async def delete_account(session: AsyncSession, user: User, *, secret_key: str) -> None:
    """Foydalanuvchi va unga tegishli barcha ma’lumotlarni o‘chiradi (DB cascade)."""
    fingerprint = telegram_id_fingerprint(user.telegram_id, secret_key)
    await session.execute(
        insert(AccountTombstone)
        .values(telegram_id_hash=fingerprint)
        .on_conflict_do_nothing(index_elements=[AccountTombstone.telegram_id_hash])
    )
    await audit.record(
        session,
        AuditAction.ACCOUNT_DELETED,
        target_type="user",
        target_id=user.id,
    )
    user_id = user.id
    session.expunge(user)
    await session.execute(delete(User).where(User.id == user_id))
    await session.flush()
