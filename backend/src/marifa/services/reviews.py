"""Ommaviy sharhlar: yozish (spam himoyasi bilan), foydali ovoz, shikoyat va moderatsiya."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import AuditAction
from marifa.core.timeutils import utcnow
from marifa.db.models import (
    Book,
    Report,
    ReportStatus,
    Review,
    ReviewStatus,
    ReviewVote,
    ShelfEntry,
    User,
)
from marifa.services import audit
from marifa.services.catalog import Page
from marifa.services.events import Event, ReviewMarkedHelpful, ReviewPublished
from marifa.services.exceptions import InvalidInputError

MIN_LENGTH = 30
MAX_LENGTH = 2_000
MIN_WORDS = 5
DAILY_LIMIT = 5
#: Shuncha shikoyatdan so‘ng sharh moderator ko‘rguncha avtomatik yashiriladi.
AUTO_HIDE_REPORTS = 3
REPORT_REASONS = ("spam", "abuse", "spoiler", "other")

_LINK_RE = re.compile(r"(https?://|www\.|t\.me/|telegram\.me/|@[A-Za-z0-9_]{4,})", re.I)
_REPEAT_RE = re.compile(r"(.)\1{7,}")


class ReviewRejected(InvalidInputError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def validate_text(raw: str) -> str:
    """Sharh matnini tekshiradi: uzunlik, havola va reklama, takroriy belgilar, “baqiriq”."""
    text = re.sub(r"[ \t]+", " ", raw).strip()
    if len(text) < MIN_LENGTH or len(text.split()) < MIN_WORDS:
        raise ReviewRejected("too_short")
    if len(text) > MAX_LENGTH:
        raise ReviewRejected("too_long")
    if _LINK_RE.search(text):
        raise ReviewRejected("links")
    if _REPEAT_RE.search(text):
        raise ReviewRejected("spam")
    letters = [c for c in text if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.6:
        raise ReviewRejected("caps")
    return text


@dataclass(frozen=True, slots=True)
class ReviewItem:
    review: Review
    author: User
    voted: bool


async def get_own(session: AsyncSession, user_id: int, book_id: int) -> Review | None:
    return (
        await session.execute(
            select(Review).where(Review.user_id == user_id, Review.book_id == book_id)
        )
    ).scalar_one_or_none()


async def publish(
    session: AsyncSession, *, user: User, book_id: int, text: str, today: date, day_start: datetime
) -> tuple[Review, list[Event]]:
    clean = validate_text(text)
    book = await session.get(Book, book_id)
    if book is None or not book.is_published:
        raise ReviewRejected("book")
    entry = (
        await session.execute(
            select(ShelfEntry).where(ShelfEntry.user_id == user.id, ShelfEntry.book_id == book_id)
        )
    ).scalar_one_or_none()
    if entry is None:
        # Sharh faqat javondagi (o‘qiyotgan yoki o‘qigan) kitobga — tasodifiy “spam” sharhlarga qarshi.
        raise ReviewRejected("not_on_shelf")

    existing = await get_own(session, user.id, book_id)
    if existing is None:
        today_count = await session.scalar(
            select(func.count(Review.id)).where(
                Review.user_id == user.id, Review.created_at >= day_start
            )
        )
        if (today_count or 0) >= DAILY_LIMIT:
            raise ReviewRejected("daily_limit")
        review = Review(user_id=user.id, book_id=book_id, text=clean, rating=entry.rating)
        session.add(review)
        await session.flush()
        return review, [ReviewPublished(user.id, book_id, review.id, today)]

    if existing.status == ReviewStatus.HIDDEN:
        raise ReviewRejected("hidden")
    existing.text = clean
    existing.rating = entry.rating
    await session.flush()
    return existing, []


async def remove_own(session: AsyncSession, user_id: int, book_id: int) -> None:
    await session.execute(
        delete(Review).where(Review.user_id == user_id, Review.book_id == book_id)
    )


async def list_for_book(
    session: AsyncSession, book_id: int, viewer_id: int, *, page: int = 0, page_size: int = 3
) -> Page[ReviewItem]:
    base = select(Review).where(Review.book_id == book_id, Review.status == ReviewStatus.PUBLISHED)
    total = int(await session.scalar(select(func.count()).select_from(base.subquery())) or 0)
    pages = max(1, -(-total // page_size))
    page = max(0, min(page, pages - 1))
    voted = select(ReviewVote.review_id).where(ReviewVote.user_id == viewer_id).scalar_subquery()
    rows = await session.execute(
        select(Review, User, Review.id.in_(voted))
        .join(User, User.id == Review.user_id)
        .where(Review.book_id == book_id, Review.status == ReviewStatus.PUBLISHED)
        .order_by(Review.helpful_count.desc(), Review.created_at.desc())
        .offset(page * page_size)
        .limit(page_size)
    )
    items = [ReviewItem(review=r, author=u, voted=bool(v)) for r, u, v in rows.all()]
    return Page(items=items, page=page, page_size=page_size, total=total)


async def count_for_book(session: AsyncSession, book_id: int) -> int:
    value = await session.scalar(
        select(func.count(Review.id)).where(
            Review.book_id == book_id, Review.status == ReviewStatus.PUBLISHED
        )
    )
    return int(value or 0)


async def toggle_helpful(
    session: AsyncSession, *, review_id: int, voter_id: int
) -> tuple[Review, list[Event]]:
    review = await session.get(Review, review_id, with_for_update=True)
    if review is None or not review.is_visible:
        raise InvalidInputError("review not found")
    if review.user_id == voter_id:
        raise InvalidInputError("own review")
    inserted = (
        await session.execute(
            insert(ReviewVote)
            .values(review_id=review_id, user_id=voter_id)
            .on_conflict_do_nothing()
            .returning(ReviewVote.user_id)
        )
    ).scalar_one_or_none()
    if inserted is None:
        await session.execute(
            delete(ReviewVote).where(
                ReviewVote.review_id == review_id, ReviewVote.user_id == voter_id
            )
        )
        review.helpful_count = max(0, review.helpful_count - 1)
        await session.flush()
        return review, []
    review.helpful_count += 1
    await session.flush()
    return review, [ReviewMarkedHelpful(review.user_id, review.id, review.helpful_count)]


async def report(session: AsyncSession, *, review_id: int, reporter_id: int, reason: str) -> bool:
    """Shikoyat qoldiradi. Takroriy shikoyat hisoblanmaydi. Yangi shikoyat bo‘lsa `True`."""
    if reason not in REPORT_REASONS:
        raise InvalidInputError("reason")
    review = await session.get(Review, review_id, with_for_update=True)
    if review is None:
        raise InvalidInputError("review not found")
    if review.user_id == reporter_id:
        raise InvalidInputError("own review")
    inserted = (
        await session.execute(
            insert(Report)
            .values(
                reporter_id=reporter_id, target_type="review", target_id=review_id, reason=reason
            )
            .on_conflict_do_nothing()
            .returning(Report.id)
        )
    ).scalar_one_or_none()
    if inserted is None:
        return False
    review.reports_count += 1
    if review.reports_count >= AUTO_HIDE_REPORTS:
        review.status = ReviewStatus.HIDDEN.value
    await session.flush()
    return True


# ───────────────────────────── Moderatsiya ─────────────────────────────


@dataclass(frozen=True, slots=True)
class ModerationItem:
    review: Review
    author: User
    book: Book
    reports: int
    reasons: list[str]


async def moderation_queue(session: AsyncSession, limit: int = 5) -> Sequence[ModerationItem]:
    rows = await session.execute(
        select(
            Review,
            User,
            Book,
            func.count(Report.id),
            func.array_agg(Report.reason),
        )
        .join(Report, (Report.target_type == "review") & (Report.target_id == Review.id))
        .join(User, User.id == Review.user_id)
        .join(Book, Book.id == Review.book_id)
        .where(Report.status == ReportStatus.OPEN)
        .group_by(Review.id, User.id, Book.id)
        .order_by(func.count(Report.id).desc(), func.min(Report.created_at))
        .limit(limit)
    )
    return [
        ModerationItem(review=r, author=u, book=b, reports=n, reasons=sorted(set(reasons)))
        for r, u, b, n, reasons in rows.all()
    ]


async def open_reports_count(session: AsyncSession) -> int:
    value = await session.scalar(
        select(func.count(func.distinct(Report.target_id))).where(
            Report.status == ReportStatus.OPEN
        )
    )
    return int(value or 0)


async def moderate(
    session: AsyncSession, *, moderator: User, review_id: int, decision: str
) -> None:
    """`keep` — sharh qoladi (shikoyatlar rad), `hide` — yashiriladi, `ban` — yashirish + bloklash."""
    review = await session.get(Review, review_id, with_for_update=True)
    if review is None or decision not in {"keep", "hide", "ban"}:
        raise InvalidInputError("bad moderation request")
    now = utcnow()
    report_status = ReportStatus.DISMISSED if decision == "keep" else ReportStatus.RESOLVED
    await session.execute(
        update(Report)
        .where(
            Report.target_type == "review",
            Report.target_id == review_id,
            Report.status == ReportStatus.OPEN,
        )
        .values(status=report_status.value, resolved_by=moderator.id, resolved_at=now)
    )
    review.status = (ReviewStatus.PUBLISHED if decision == "keep" else ReviewStatus.HIDDEN).value
    if decision == "keep":
        review.reports_count = 0
    if decision == "ban":
        author = await session.get(User, review.user_id)
        if author is not None and not author.role_enum.at_least(moderator.role_enum):
            author.is_blocked = True
            author.blocked_reason = "review_moderation"
    await audit.record(
        session,
        AuditAction.CONTENT_MODERATED,
        actor_id=moderator.id,
        target_type="review",
        target_id=review_id,
        meta={"decision": decision},
    )
    await session.flush()
