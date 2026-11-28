"""Ommaviy profillar — faqat profilini ochiq qilgan kitobxonlar uchun."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.db.models import Book, Review, ReviewStatus, ShelfEntry, ShelfStatus, User
from marifa.services import achievements, reading_stats


@dataclass(frozen=True, slots=True)
class PublicProfile:
    user: User
    books: int
    pages: int
    achievements: int
    reviews: int
    recent: Sequence[Book]


async def public_profile(session: AsyncSession, user_id: int, tz: ZoneInfo) -> PublicProfile | None:
    user = await session.get(User, user_id)
    if user is None or not user.is_profile_public or user.is_blocked or not user.is_onboarded:
        return None
    totals = await reading_stats.totals(session, user.id, tz)
    reviews = await session.scalar(
        select(func.count(Review.id)).where(
            Review.user_id == user.id, Review.status == ReviewStatus.PUBLISHED
        )
    )
    recent = (
        (
            await session.execute(
                select(Book)
                .join(ShelfEntry, ShelfEntry.book_id == Book.id)
                .where(
                    ShelfEntry.user_id == user.id,
                    ShelfEntry.status == ShelfStatus.FINISHED,
                    Book.is_published,
                )
                .order_by(ShelfEntry.finished_at.desc().nulls_last())
                .limit(3)
            )
        )
        .scalars()
        .all()
    )
    return PublicProfile(
        user=user,
        books=totals.books_finished,
        pages=totals.pages,
        achievements=len(await achievements.unlocked(session, user.id)),
        reviews=int(reviews or 0),
        recent=recent,
    )
