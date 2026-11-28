"""Kutubxona: ro‘yxatlar, kitob va muallif sahifalari, qidiruv, ko‘rishlar statistikasi.

Saralashlar faqat real ma’lumotga tayanadi:
* `new`      — katalogga qo‘shilgan sana;
* `popular`  — kitob sahifasini ochgan noyob kitobxonlar soni (barcha vaqt);
* `trending` — o‘sha ko‘rsatkich so‘nggi 7 kun ichida.
Ko‘rishlari yo‘q kitoblar “mashhur” yoki “trend” ro‘yxatiga sun’iy ravishda kiritilmaydi.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from math import ceil

from sqlalchemy import Select, and_, case, distinct, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from marifa.core.text_search import normalize
from marifa.db.models import (
    Author,
    Book,
    BookAuthor,
    BookCategory,
    BookSource,
    BookView,
    Category,
    SearchQuery,
    ShelfEntry,
    ShelfStatus,
)

PAGE_SIZE = 8
TRENDING_DAYS = 7
SEARCH_MIN_LENGTH = 2
SEARCH_MAX_LENGTH = 64
#: pg_trgm `word_similarity` chegarasi: “qodiry” → “Qodiriy”, “dostoevskiy” → “Dostoyevskiy”.
SIMILARITY_THRESHOLD = 0.55
#: “Eng yuqori baholanganlar”ga kirish uchun minimal baholar soni (bitta baho bilan cho‘qqiga
#: chiqib qolmaslik uchun platforma o‘sishi bilan oshiriladi).
MIN_RATINGS_FOR_TOP = 1


class BookSort(StrEnum):
    NEW = "new"
    POPULAR = "popular"
    TRENDING = "trending"
    MOST_READ = "most_read"
    TOP_RATED = "top_rated"


@dataclass(frozen=True, slots=True)
class Page[T]:
    items: Sequence[T]
    page: int
    page_size: int
    total: int

    @property
    def pages(self) -> int:
        return max(1, ceil(self.total / self.page_size))

    @property
    def has_prev(self) -> bool:
        return self.page > 0

    @property
    def has_next(self) -> bool:
        return self.page + 1 < self.pages


@dataclass(frozen=True, slots=True)
class LibraryOverview:
    books: int
    authors: int


@dataclass(frozen=True, slots=True)
class AuthorRow:
    author: Author
    books: int


def _clamp_page(page: int) -> int:
    return max(0, min(page, 10_000))


def _with_authors(stmt: Select[tuple[Book]]) -> Select[tuple[Book]]:
    return stmt.options(selectinload(Book.authors))


async def _paginate(
    session: AsyncSession, stmt: Select[tuple[Book]], page: int, page_size: int
) -> Page[Book]:
    total = int(
        await session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    )
    # Eskirgan tugma mavjud bo‘lmagan sahifani so‘rasa — oxirgi sahifani ko‘rsatamiz.
    page = min(_clamp_page(page), max(0, ceil(total / page_size) - 1))
    items = (
        (await session.execute(_with_authors(stmt).offset(page * page_size).limit(page_size)))
        .scalars()
        .unique()
        .all()
    )
    return Page(items=items, page=page, page_size=page_size, total=total)


def _viewers(since: date | None = None):  # type: ignore[no-untyped-def]
    stmt = select(
        BookView.book_id.label("book_id"),
        func.count(distinct(BookView.user_id)).label("viewers"),
    ).group_by(BookView.book_id)
    if since is not None:
        stmt = stmt.where(BookView.viewed_on >= since)
    return stmt.subquery()


# ───────────────────────────── Umumiy ko‘rinish ─────────────────────────────


async def overview(session: AsyncSession) -> LibraryOverview:
    books = await session.scalar(select(func.count(Book.id)).where(Book.is_published))
    authors = await session.scalar(
        select(func.count(distinct(BookAuthor.author_id)))
        .join(Book, Book.id == BookAuthor.book_id)
        .where(Book.is_published)
    )
    return LibraryOverview(books=int(books or 0), authors=int(authors or 0))


async def category_book_counts(session: AsyncSession) -> dict[int, int]:
    rows = await session.execute(
        select(BookCategory.category_id, func.count(BookCategory.book_id))
        .join(Book, Book.id == BookCategory.book_id)
        .where(Book.is_published)
        .group_by(BookCategory.category_id)
    )
    return {category_id: count for category_id, count in rows.all()}


async def get_category(session: AsyncSession, category_id: int) -> Category | None:
    category = await session.get(Category, category_id)
    return category if category is not None and category.is_active else None


# ───────────────────────────── Ro‘yxatlar ─────────────────────────────


async def list_books(
    session: AsyncSession,
    *,
    sort: BookSort,
    today: date,
    page: int = 0,
    page_size: int = PAGE_SIZE,
) -> Page[Book]:
    stmt = select(Book).where(Book.is_published)
    if sort is BookSort.NEW:
        stmt = stmt.order_by(Book.created_at.desc(), Book.id.desc())
    elif sort is BookSort.MOST_READ:
        readers = (
            select(ShelfEntry.book_id, func.count(ShelfEntry.id).label("readers"))
            .where(ShelfEntry.status == ShelfStatus.FINISHED)
            .group_by(ShelfEntry.book_id)
            .subquery()
        )
        stmt = stmt.join(readers, readers.c.book_id == Book.id).order_by(
            readers.c.readers.desc(), Book.title
        )
    elif sort is BookSort.TOP_RATED:
        ratings = (
            select(
                ShelfEntry.book_id,
                func.avg(ShelfEntry.rating).label("avg"),
                func.count(ShelfEntry.rating).label("votes"),
            )
            .where(ShelfEntry.rating.is_not(None))
            .group_by(ShelfEntry.book_id)
            .having(func.count(ShelfEntry.rating) >= MIN_RATINGS_FOR_TOP)
            .subquery()
        )
        stmt = stmt.join(ratings, ratings.c.book_id == Book.id).order_by(
            ratings.c.avg.desc(), ratings.c.votes.desc(), Book.title
        )
    else:
        since = today - timedelta(days=TRENDING_DAYS - 1) if sort is BookSort.TRENDING else None
        viewers = _viewers(since)
        stmt = stmt.join(viewers, viewers.c.book_id == Book.id).order_by(
            viewers.c.viewers.desc(), Book.title
        )
    return await _paginate(session, stmt, page, page_size)


async def list_category_books(
    session: AsyncSession, category_id: int, *, page: int = 0, page_size: int = PAGE_SIZE
) -> Page[Book]:
    """Janr sahifasi alifbo bo‘yicha — barqaror tartib: kitobni ochib qaytganda sahifa o‘zgarmaydi.

    Mashhurlik bo‘yicha tartib — alohida “Eng mashhurlari” to‘plamida.
    """
    stmt = (
        select(Book)
        .join(BookCategory, BookCategory.book_id == Book.id)
        .where(Book.is_published, BookCategory.category_id == category_id)
        .order_by(Book.title, Book.id)
    )
    return await _paginate(session, stmt, page, page_size)


async def list_authors(
    session: AsyncSession, *, page: int = 0, page_size: int = PAGE_SIZE
) -> Page[AuthorRow]:
    counts = (
        select(BookAuthor.author_id, func.count(BookAuthor.book_id).label("books"))
        .join(Book, Book.id == BookAuthor.book_id)
        .where(Book.is_published)
        .group_by(BookAuthor.author_id)
        .subquery()
    )
    total = await session.scalar(select(func.count()).select_from(counts))
    page = _clamp_page(page)
    rows = await session.execute(
        select(Author, counts.c.books)
        .join(counts, counts.c.author_id == Author.id)
        .order_by(Author.name)
        .offset(page * page_size)
        .limit(page_size)
    )
    items = [AuthorRow(author=author, books=books) for author, books in rows.all()]
    return Page(items=items, page=page, page_size=page_size, total=int(total or 0))


# ───────────────────────────── Sahifalar ─────────────────────────────


async def get_book(session: AsyncSession, book_id: int) -> Book | None:
    result = await session.execute(
        select(Book)
        .where(Book.id == book_id, Book.is_published)
        .options(
            selectinload(Book.authors),
            selectinload(Book.categories),
            selectinload(Book.tags),
            selectinload(Book.publisher),
            selectinload(Book.sources),
        )
    )
    return result.scalar_one_or_none()


def active_sources(book: Book) -> list[BookSource]:
    return [source for source in book.sources if source.is_active]


async def book_viewers(session: AsyncSession, book_id: int) -> int:
    value = await session.scalar(
        select(func.count(distinct(BookView.user_id))).where(BookView.book_id == book_id)
    )
    return int(value or 0)


async def record_view(session: AsyncSession, *, user_id: int, book_id: int, today: date) -> bool:
    """Ko‘rishni qayd etadi. Foydalanuvchi bu kitobni birinchi marta ochgan bo‘lsa `True`."""
    seen_before = await session.scalar(
        select(func.count()).where(BookView.user_id == user_id, BookView.book_id == book_id)
    )
    await session.execute(
        insert(BookView)
        .values(user_id=user_id, book_id=book_id, viewed_on=today)
        .on_conflict_do_nothing()
    )
    return not seen_before


async def get_author(session: AsyncSession, author_id: int) -> Author | None:
    return await session.get(Author, author_id)


async def author_books(session: AsyncSession, author_id: int) -> Sequence[Book]:
    result = await session.execute(
        select(Book)
        .join(BookAuthor, BookAuthor.book_id == Book.id)
        .where(BookAuthor.author_id == author_id, Book.is_published)
        .order_by(Book.publication_year.asc().nulls_first(), Book.title)
        .options(selectinload(Book.authors))
    )
    return result.scalars().unique().all()


# ───────────────────────────── Qidiruv ─────────────────────────────


def _token_condition(token: str):  # type: ignore[no-untyped-def]
    if len(token) < 3:
        # Qisqa so‘zlar faqat so‘z boshidan mos kelsin («ok» → «okean», lekin «xoking» emas).
        return func.concat(" ", Book.search_text).contains(f" {token}", autoescape=True)
    return Book.search_text.contains(token, autoescape=True)


def _search_condition(normalized: str):  # type: ignore[no-untyped-def]
    tokens = normalized.split()[:6]
    all_tokens = and_(*(_token_condition(token) for token in tokens))
    similarity = func.word_similarity(normalized, Book.search_text)
    if len(normalized) < 4:
        return all_tokens, all_tokens, similarity
    return or_(all_tokens, similarity >= SIMILARITY_THRESHOLD), all_tokens, similarity


async def search_books(
    session: AsyncSession, query: str, *, page: int = 0, page_size: int = PAGE_SIZE
) -> Page[Book]:
    normalized = normalize(query)
    if len(normalized) < SEARCH_MIN_LENGTH:
        return Page(items=[], page=0, page_size=page_size, total=0)

    condition, all_tokens, similarity = _search_condition(normalized)
    stmt = (
        select(Book)
        .where(Book.is_published, condition)
        .order_by(
            case((Book.search_text.startswith(normalized, autoescape=True), 0), else_=1),
            case((all_tokens, 0), else_=1),
            similarity.desc(),
            Book.title,
        )
    )
    return await _paginate(session, stmt, page, page_size)


async def search_authors(session: AsyncSession, query: str, *, limit: int = 3) -> Sequence[Author]:
    normalized = normalize(query)
    if len(normalized) < 3:
        return []
    similarity = func.word_similarity(normalized, Author.search_text)
    result = await session.execute(
        select(Author)
        .where(
            or_(
                Author.search_text.contains(normalized, autoescape=True),
                similarity >= SIMILARITY_THRESHOLD + 0.1,
            )
        )
        .order_by(similarity.desc(), Author.name)
        .limit(limit)
    )
    return result.scalars().all()


async def log_search(
    session: AsyncSession, *, user_id: int, query: str, results: int
) -> SearchQuery:
    entry = SearchQuery(
        user_id=user_id,
        query=query[:SEARCH_MAX_LENGTH],
        normalized=normalize(query)[:128],
        results_count=results,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_search(session: AsyncSession, search_id: int, user_id: int) -> SearchQuery | None:
    """Foydalanuvchi faqat o‘z qidiruvini qayta ocha oladi."""
    entry = await session.get(SearchQuery, search_id)
    return entry if entry is not None and entry.user_id == user_id else None


@dataclass(frozen=True, slots=True)
class ZeroResultQuery:
    normalized: str
    times: int


async def top_zero_result_queries(
    session: AsyncSession, *, since: datetime, limit: int = 5
) -> Sequence[ZeroResultQuery]:
    rows = await session.execute(
        select(SearchQuery.normalized, func.count(SearchQuery.id).label("times"))
        .where(SearchQuery.results_count == 0, SearchQuery.created_at >= since)
        .group_by(SearchQuery.normalized)
        .order_by(func.count(SearchQuery.id).desc(), SearchQuery.normalized)
        .limit(limit)
    )
    return [ZeroResultQuery(normalized=n, times=t) for n, t in rows.all()]


# ───────────────────────────── Qidiruv indeksi ─────────────────────────────


def build_search_text(book: Book) -> str:
    parts: list[str] = [book.title, book.original_title or ""]
    parts += [author.name for author in book.authors]
    parts += [tag.name for tag in book.tags]
    parts += [category.name for category in book.categories]
    return normalize(" ".join(parts))
