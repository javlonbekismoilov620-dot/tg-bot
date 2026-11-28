"""Tavsiyalar orkestratori: nomzodlar → provayder (AI yoki qoidaviy) → tekshiruv → jurnal."""

from __future__ import annotations

import hashlib
import time as monotonic_time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from marifa.config import Settings
from marifa.db.models import (
    Book,
    BookCategory,
    Category,
    RecommendationItem,
    RecommendationRequest,
    ShelfEntry,
    ShelfStatus,
    User,
    UserFavoriteCategory,
)
from marifa.logging import get_logger
from marifa.services.recommender.rules import RuleBasedRecommender, diversify, rank, reason_text
from marifa.services.recommender.types import (
    Answers,
    Candidate,
    Pick,
    ReaderProfile,
    Recommender,
    RecommenderUnavailable,
)

log = get_logger(__name__)

LIMIT = 5
#: AI’ga yuboriladigan nomzodlar soni (qoidaviy oldindan saralangan) — so‘rov kichik va arzon.
AI_CANDIDATES = 25
#: Shu muddat ichida tavsiya qilingan kitob o‘qib tugatilsa — bonus.
RECOMMENDATION_BONUS_WINDOW = timedelta(days=90)
#: Baholanadigan nomzodlarning yuqori chegarasi (katalog kattalashsa ham so‘rov yengil qoladi).
CANDIDATE_POOL = 400
#: “Boshqa variantlar”: shu muddatda xuddi shu javoblar bilan tavsiya qilinganlar takrorlanmaydi.
REPEAT_WINDOW = timedelta(hours=6)


@dataclass(frozen=True, slots=True)
class RecommendedBook:
    book: Book
    reason: str


@dataclass(frozen=True, slots=True)
class Result:
    request: RecommendationRequest
    items: Sequence[RecommendedBook]

    @property
    def by_ai(self) -> bool:
        return self.request.provider != "rules"


@lru_cache(maxsize=4)
def _claude(api_key: str, model: str, timeout: float) -> Recommender:
    from marifa.services.recommender.claude import ClaudeRecommender

    return ClaudeRecommender(api_key=api_key, model=model, timeout=timeout)


def ai_provider(settings: Settings) -> Recommender | None:
    if settings.ai_provider != "anthropic" or settings.anthropic_api_key is None:
        return None
    return _claude(
        settings.anthropic_api_key.get_secret_value(),
        settings.ai_model,
        settings.ai_timeout_seconds,
    )


# ───────────────────────────── Ma’lumot tayyorlash ─────────────────────────────


async def _profile(session: AsyncSession, user: User, answers: Answers) -> ReaderProfile:
    favorites = (
        await session.execute(
            select(Category.id, Category.name)
            .join(UserFavoriteCategory, UserFavoriteCategory.category_id == Category.id)
            .where(UserFavoriteCategory.user_id == user.id)
        )
    ).all()
    finished = (
        await session.execute(
            select(Book.title)
            .join(ShelfEntry, ShelfEntry.book_id == Book.id)
            .where(ShelfEntry.user_id == user.id, ShelfEntry.status == ShelfStatus.FINISHED)
            .order_by(ShelfEntry.finished_at.desc().nulls_last())
            .limit(5)
        )
    ).scalars()
    category_name = None
    if answers.category_id is not None:
        category = await session.get(Category, answers.category_id)
        category_name = category.name if category else None
    return ReaderProfile(
        interests=tuple(user.interests),
        favorite_category_ids=tuple(c for c, _ in favorites),
        favorite_categories=tuple(n for _, n in favorites),
        recently_finished=tuple(finished),
        category_name=category_name,
    )


async def _candidates(
    session: AsyncSession,
    user: User,
    exclude: Sequence[int] = (),
    *,
    category_id: int | None = None,
) -> list[Candidate]:
    """Javondagi kitoblar (o‘qiyotgan, o‘qigan, rejadagi) va istisnolar chiqarib tashlanadi."""
    on_shelf = select(ShelfEntry.book_id).where(ShelfEntry.user_id == user.id)
    ratings = (
        select(
            ShelfEntry.book_id,
            func.avg(ShelfEntry.rating).label("avg"),
            func.count(ShelfEntry.rating).label("n"),
        )
        .where(ShelfEntry.rating.is_not(None))
        .group_by(ShelfEntry.book_id)
        .subquery()
    )
    stmt = (
        select(Book, ratings.c.avg, ratings.c.n)
        .outerjoin(ratings, ratings.c.book_id == Book.id)
        .where(Book.is_published, Book.id.not_in(on_shelf))
        .order_by(ratings.c.n.desc().nulls_last(), Book.id)
        .limit(CANDIDATE_POOL)
        .options(selectinload(Book.authors), selectinload(Book.categories), selectinload(Book.tags))
    )
    if exclude:
        stmt = stmt.where(Book.id.not_in(list(exclude)))
    if category_id is not None:
        # Tanlangan janr kitoblari pool’dan tushib qolmasin — ular birinchi navbatda olinadi.
        in_category = select(BookCategory.book_id).where(BookCategory.category_id == category_id)
        stmt = stmt.order_by(None).order_by(
            Book.id.in_(in_category).desc(), ratings.c.n.desc().nulls_last(), Book.id
        )
    rows = (await session.execute(stmt)).unique().all()
    return [
        Candidate(
            book_id=book.id,
            title=book.title,
            authors=tuple(a.name for a in book.authors),
            author_ids=tuple(a.id for a in book.authors),
            year=book.publication_year,
            page_count=book.page_count,
            category_ids=tuple(c.id for c in book.categories),
            categories=tuple(c.name for c in book.categories),
            tags=tuple(t.name for t in book.tags),
            description=book.description,
            search_text=book.search_text,
            rating_avg=float(avg) if avg is not None else None,
            rating_count=int(n or 0),
        )
        for book, avg, n in rows
    ]


async def ai_requests_today(session: AsyncSession, user_id: int, day_start: datetime) -> int:
    """Bugungi AI urinishlari — muvaffaqiyatsizlari ham (ular ham xarajat bo‘lishi mumkin)."""
    attempted = or_(
        RecommendationRequest.provider != "rules",
        and_(
            RecommendationRequest.fallback_reason.is_not(None),
            RecommendationRequest.fallback_reason != "daily_limit",
        ),
    )
    value = await session.scalar(
        select(func.count(RecommendationRequest.id)).where(
            RecommendationRequest.user_id == user_id,
            attempted,
            RecommendationRequest.created_at >= day_start,
        )
    )
    return int(value or 0)


# ───────────────────────────── Tavsiya ─────────────────────────────


async def recommend(
    session: AsyncSession,
    user: User,
    answers: Answers,
    *,
    settings: Settings,
    today: date,
    provider: Recommender | None = None,
    exclude: Sequence[int] = (),
) -> Result:
    profile = await _profile(session, user, answers)
    candidates = await _candidates(session, user, exclude, category_id=answers.category_id)
    rules = RuleBasedRecommender()
    ranked = rank(candidates, profile, answers)

    chosen_provider: Recommender = rules
    fallback_reason: str | None = None
    ai = provider if provider is not None else ai_provider(settings)
    if ai is not None:
        day_start = datetime.combine(today, time.min, tzinfo=settings.tz)
        if await ai_requests_today(session, user.id, day_start) >= settings.ai_daily_limit:
            fallback_reason = "daily_limit"
        else:
            chosen_provider = ai

    started = monotonic_time.monotonic()
    picks: list[Pick] = []
    if chosen_provider is not rules:
        # AI javobi o‘nlab soniya olishi mumkin: shu vaqtda DB ulanishini band qilib turmaymiz
        # (hozircha faqat o‘qish bo‘ldi; `expire_on_commit=False` — obyektlar yaroqli qoladi).
        await session.commit()
        shortlist = [s.candidate for s in ranked[:AI_CANDIDATES]]
        try:
            picks = await chosen_provider.recommend(profile, answers, shortlist, limit=LIMIT)
        except RecommenderUnavailable as exc:
            log.warning("ai_recommender_unavailable", reason=exc.reason)
            fallback_reason, chosen_provider = exc.reason, rules
    if chosen_provider is rules:
        picks = await rules.recommend(profile, answers, candidates, limit=LIMIT)
    elif len(picks) < 3:
        # AI kam tanladi — qoidaviy natijalar bilan to‘ldiramiz.
        taken = {p.book_id for p in picks}
        for item in diversify([s for s in ranked if s.candidate.book_id not in taken], LIMIT):
            if len(picks) >= 3:
                break
            picks.append(Pick(book_id=item.candidate.book_id, reason=reason_text(item)))
    latency = int((monotonic_time.monotonic() - started) * 1000)

    request = RecommendationRequest(
        user_id=user.id,
        answers=answers.to_dict(),
        provider=chosen_provider.name,
        model=chosen_provider.model,
        latency_ms=latency if chosen_provider is not rules else None,
        fallback_reason=fallback_reason,
    )
    session.add(request)
    await session.flush()
    for position, pick in enumerate(picks):
        session.add(
            RecommendationItem(
                request_id=request.id, position=position, book_id=pick.book_id, reason=pick.reason
            )
        )
    await session.flush()
    log.info(
        "recommendation", provider=request.provider, items=len(picks), fallback=fallback_reason
    )
    return await load(session, request.id, user.id)  # type: ignore[return-value]


async def load(session: AsyncSession, request_id: int, user_id: int) -> Result | None:
    """Saqlangan tavsiyani ochadi (faqat egasi)."""
    request = await session.get(RecommendationRequest, request_id)
    if request is None or request.user_id != user_id:
        return None
    rows = await session.execute(
        select(RecommendationItem, Book)
        .join(Book, Book.id == RecommendationItem.book_id)
        .where(RecommendationItem.request_id == request_id, Book.is_published)
        .order_by(RecommendationItem.position)
        .options(selectinload(Book.authors))
    )
    items = [RecommendedBook(book=book, reason=item.reason) for item, book in rows.all()]
    return Result(request=request, items=items)


async def last_request(session: AsyncSession, user_id: int) -> RecommendationRequest | None:
    return await session.scalar(
        select(RecommendationRequest)
        .where(RecommendationRequest.user_id == user_id)
        .order_by(RecommendationRequest.created_at.desc(), RecommendationRequest.id.desc())
        .limit(1)
    )


async def recently_recommended(
    session: AsyncSession, user_id: int, answers: Answers, since: datetime
) -> list[int]:
    """Yaqinda xuddi shu javoblar bilan tavsiya qilingan kitoblar (“Boshqa variantlar” uchun)."""
    rows = await session.execute(
        select(RecommendationItem.book_id)
        .join(RecommendationRequest, RecommendationRequest.id == RecommendationItem.request_id)
        .where(
            RecommendationRequest.user_id == user_id,
            RecommendationRequest.answers == answers.to_dict(),
            RecommendationRequest.created_at >= since,
        )
        .distinct()
    )
    return list(rows.scalars())


async def was_recommended(
    session: AsyncSession, user_id: int, book_id: int, since: datetime
) -> bool:
    value = await session.scalar(
        select(func.count())
        .select_from(RecommendationItem)
        .join(RecommendationRequest, RecommendationRequest.id == RecommendationItem.request_id)
        .where(
            RecommendationRequest.user_id == user_id,
            RecommendationItem.book_id == book_id,
            RecommendationRequest.created_at >= since,
        )
    )
    return bool(value)


# ───────────────────────────── Kun kitobi ─────────────────────────────


async def daily_pick(session: AsyncSession, user: User, today: date) -> Book | None:
    """Kun kitobi: profilga eng mos 5 ta kitobdan sanaga qarab bittasi (har kuni yangisi)."""
    answers = Answers()
    profile = await _profile(session, user, answers)
    best = diversify(rank(await _candidates(session, user), profile, answers), 5)
    if not best:
        return None
    seed = int(hashlib.sha256(f"{user.id}:{today.isoformat()}".encode()).hexdigest()[:8], 16)
    book_id = best[seed % len(best)].candidate.book_id
    return await session.scalar(
        select(Book).where(Book.id == book_id).options(selectinload(Book.authors))
    )
