"""Tanga do‘koni: kosmetik buyumlarni sotib olish va taqish."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import CoinReason
from marifa.core.shop import ITEMS_BY_CODE, ItemKind, ShopItem
from marifa.db.models import Purchase, User
from marifa.services import coins
from marifa.services.exceptions import InvalidInputError


def get_item(code: str) -> ShopItem:
    item = ITEMS_BY_CODE.get(code)
    if item is None:
        raise InvalidInputError("unknown item")
    return item


async def owned(session: AsyncSession, user_id: int) -> set[str]:
    rows = await session.execute(select(Purchase.item_code).where(Purchase.user_id == user_id))
    return set(rows.scalars())


async def buy(session: AsyncSession, user: User, code: str) -> bool:
    """Sotib oladi va darhol taqadi. Allaqachon olingan bo‘lsa `False` (tanga yechilmaydi).

    Balans yetmasa `InsufficientCoinsError` ko‘tariladi — hech narsa o‘zgarmaydi.
    """
    item = get_item(code)
    # SAVEPOINT: balans yetmasa faqat xarid bekor bo‘ladi, so‘rovning qolgan ishlari saqlanadi.
    async with session.begin_nested():
        inserted = (
            await session.execute(
                insert(Purchase)
                .values(user_id=user.id, item_code=item.code, price=item.price)
                .on_conflict_do_nothing()
                .returning(Purchase.item_code)
            )
        ).scalar_one_or_none()
        if inserted is None:
            return False
        await coins.apply_transaction(
            session,
            user_id=user.id,
            amount=-item.price,
            reason=CoinReason.PURCHASE,
            idempotency_key=f"purchase:{user.id}:{item.code}",
            description=item.title,
        )
    equip(user, item)
    await session.flush()
    return True


def equip(user: User, item: ShopItem) -> None:
    if item.kind is ItemKind.FRAME:
        user.profile_frame = item.code
    else:
        user.profile_badge = item.code


async def toggle_equip(session: AsyncSession, user: User, code: str) -> bool:
    """Taqilgan bo‘lsa yechadi, aks holda taqadi. Natija — endi taqilganmi."""
    item = get_item(code)
    if code not in await owned(session, user.id):
        raise InvalidInputError("not owned")
    attr = "profile_frame" if item.kind is ItemKind.FRAME else "profile_badge"
    worn = getattr(user, attr) == code
    setattr(user, attr, None if worn else code)
    await session.flush()
    return not worn
