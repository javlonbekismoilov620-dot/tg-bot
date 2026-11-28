"""Katalog API: janrlar, kitoblar (qidiruv, saralash), mualliflar."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status

from marifa.api.deps import OptionalUserDep, SessionDep, SettingsDep
from marifa.api.schemas import (
    AuthorDetailOut,
    AuthorOut,
    AuthorPageOut,
    AuthorRefOut,
    BookDetailOut,
    BookPageOut,
    BookSummaryOut,
    CategoryOut,
    CategoryWithCountOut,
    SourceOut,
)
from marifa.core.timeutils import local_today
from marifa.db.models import Book
from marifa.services import catalog, users
from marifa.services.catalog import BookSort

router = APIRouter(prefix="/api/v1", tags=["catalog"])


def _summary(book: Book) -> BookSummaryOut:
    return BookSummaryOut(
        id=book.id,
        slug=book.slug,
        title=book.title,
        authors=[AuthorRefOut(id=a.id, name=a.name) for a in book.authors],
        publication_year=book.publication_year,
        cover_url=book.cover_url,
    )


@router.get("/categories", response_model=list[CategoryWithCountOut])
async def list_categories(session: SessionDep) -> list[CategoryWithCountOut]:
    categories = await users.list_active_categories(session)
    counts = await catalog.category_book_counts(session)
    return [
        CategoryWithCountOut(
            id=c.id, slug=c.slug, name=c.name, emoji=c.emoji, book_count=counts.get(c.id, 0)
        )
        for c in categories
    ]


@router.get("/books", response_model=BookPageOut)
async def list_books(
    session: SessionDep,
    settings: SettingsDep,
    q: Annotated[str | None, Query(max_length=catalog.SEARCH_MAX_LENGTH)] = None,
    category: int | None = None,
    sort: Literal["new", "popular", "trending"] = "new",
    page: Annotated[int, Query(ge=0, le=10_000)] = 0,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> BookPageOut:
    if q:
        result = await catalog.search_books(session, q, page=page, page_size=page_size)
    elif category is not None:
        result = await catalog.list_category_books(
            session, category, page=page, page_size=page_size
        )
    else:
        result = await catalog.list_books(
            session,
            sort=BookSort(sort),
            today=local_today(settings.tz),
            page=page,
            page_size=page_size,
        )
    return BookPageOut(
        items=[_summary(b) for b in result.items],
        page=result.page,
        pages=result.pages,
        total=result.total,
    )


@router.get("/books/{book_id}", response_model=BookDetailOut)
async def read_book(
    book_id: int, session: SessionDep, settings: SettingsDep, current: OptionalUserDep
) -> BookDetailOut:
    book = await catalog.get_book(session, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "book not found")
    if current is not None:
        await catalog.record_view(
            session, user_id=current.user.id, book_id=book.id, today=local_today(settings.tz)
        )
    summary = _summary(book)
    return BookDetailOut(
        **summary.model_dump(),
        original_title=book.original_title,
        description=book.description,
        language=book.language,
        page_count=book.page_count,
        isbn=book.isbn,
        publisher=book.publisher.name if book.publisher else None,
        categories=[
            CategoryOut(id=c.id, slug=c.slug, name=c.name, emoji=c.emoji) for c in book.categories
        ],
        tags=[t.name for t in book.tags],
        sources=[
            SourceOut(kind=s.kind, label=s.label, url=s.url) for s in catalog.active_sources(book)
        ],
        viewers=await catalog.book_viewers(session, book.id),
    )


@router.get("/authors", response_model=AuthorPageOut)
async def list_authors(
    session: SessionDep,
    page: Annotated[int, Query(ge=0, le=10_000)] = 0,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> AuthorPageOut:
    result = await catalog.list_authors(session, page=page, page_size=page_size)
    return AuthorPageOut(
        items=[
            AuthorOut(
                id=r.author.id,
                slug=r.author.slug,
                name=r.author.name,
                years=r.author.years,
                books=r.books,
            )
            for r in result.items
        ],
        page=result.page,
        pages=result.pages,
        total=result.total,
    )


@router.get("/authors/{author_id}", response_model=AuthorDetailOut)
async def read_author(author_id: int, session: SessionDep) -> AuthorDetailOut:
    author = await catalog.get_author(session, author_id)
    if author is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "author not found")
    books = await catalog.author_books(session, author.id)
    return AuthorDetailOut(
        id=author.id,
        slug=author.slug,
        name=author.name,
        years=author.years,
        bio=author.bio,
        photo_url=author.photo_url,
        books=[_summary(b) for b in books],
    )
