"""Admin: kitoblar, mualliflar va janrlarni boshqarish. Har bir o‘zgarish audit jurnaliga yoziladi.

Validatsiya katalog importi bilan bir xil qoidalarda (faqat `https`, ISBN nazorat raqami, til
kodlari, fayl manbasi uchun litsenziya izohi majburiy — mualliflik huquqi).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from marifa.core.enums import AuditAction
from marifa.core.isbn import normalize_isbn
from marifa.core.text_search import normalize, slugify
from marifa.db.models import (
    Author,
    Book,
    BookAuthor,
    BookCategory,
    BookSource,
    BookTag,
    Category,
    Tag,
    User,
)
from marifa.services import audit
from marifa.services.catalog import build_search_text
from marifa.services.catalog_import import LANGUAGES, SourceIn
from marifa.services.exceptions import InvalidInputError

PAGE_SIZE = 20

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Https = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^https://\S+$", max_length=512)
]


class BookForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Short
    original_title: Annotated[str, StringConstraints(max_length=255)] | None = None
    description: Annotated[str, StringConstraints(max_length=5000)] | None = None
    language: str | None = None
    publication_year: int | None = Field(default=None, ge=-3000, le=2100)
    page_count: int | None = Field(default=None, gt=0, le=20_000)
    isbn: str | None = None
    cover_url: Https | None = None
    is_published: bool = True
    author_ids: list[int] = Field(min_length=1, max_length=10)
    category_ids: list[int] = Field(min_length=1, max_length=5)
    tags: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)]
    ] = Field(default_factory=list, max_length=10)
    sources: list[SourceIn] = Field(default_factory=list, max_length=10)

    @field_validator(
        "original_title", "description", "language", "isbn", "cover_url", mode="before"
    )
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("language")
    @classmethod
    def _language(cls, value: str | None) -> str | None:
        if value is not None and value not in LANGUAGES:
            raise ValueError("unknown language")
        return value

    @field_validator("isbn")
    @classmethod
    def _isbn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_isbn(value)
        if normalized is None:
            raise ValueError("invalid isbn")
        return normalized


@dataclass(frozen=True, slots=True)
class AdminPage[T]:
    items: Sequence[T]
    page: int
    pages: int
    total: int


def _like(query: str) -> str:
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


async def _unique_slug(
    session: AsyncSession, model: type[Book] | type[Author] | type[Category], base: str
) -> str:
    base = (base or "item")[:150]
    slug, n = base, 2
    while await session.scalar(select(func.count()).select_from(model).where(model.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    return slug


# ───────────────────────────── Kitoblar ─────────────────────────────


async def list_books(session: AsyncSession, *, query: str = "", page: int = 0) -> AdminPage[Book]:
    """Barcha kitoblar, nashr qilinmaganlari ham (oddiy foydalanuvchi ularni ko‘rmaydi)."""
    stmt = select(Book)
    key = normalize(query)
    if key:
        stmt = stmt.where(or_(Book.search_text.ilike(_like(key)), Book.isbn == query.strip()))
    total = int(await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(page, 0), pages - 1)
    rows = await session.execute(
        stmt.order_by(Book.id.desc())
        .offset(page * PAGE_SIZE)
        .limit(PAGE_SIZE)
        .options(selectinload(Book.authors))
    )
    return AdminPage(items=list(rows.scalars()), page=page, pages=pages, total=total)


async def get_book(session: AsyncSession, book_id: int) -> Book | None:
    return await session.scalar(
        select(Book)
        .where(Book.id == book_id)
        .options(
            selectinload(Book.authors),
            selectinload(Book.categories),
            selectinload(Book.tags),
            selectinload(Book.sources),
        )
        .execution_options(populate_existing=True)
    )


async def _require_book(session: AsyncSession, book_id: int) -> Book:
    book = await get_book(session, book_id)
    if book is None:
        raise InvalidInputError("book not found")
    return book


async def _check_references(session: AsyncSession, form: BookForm, book_id: int | None) -> None:
    authors = set(form.author_ids)
    found = await session.scalar(
        select(func.count()).select_from(Author).where(Author.id.in_(authors))
    )
    if found != len(authors):
        raise InvalidInputError("unknown author")
    categories = set(form.category_ids)
    found = await session.scalar(
        select(func.count()).select_from(Category).where(Category.id.in_(categories))
    )
    if found != len(categories):
        raise InvalidInputError("unknown category")
    if form.isbn:
        clash = await session.scalar(select(Book.id).where(Book.isbn == form.isbn))
        if clash is not None and clash != book_id:
            raise InvalidInputError("isbn already exists")


async def _write_relations(session: AsyncSession, book: Book, form: BookForm) -> None:
    for table in (BookAuthor, BookCategory, BookTag, BookSource):
        await session.execute(delete(table).where(table.book_id == book.id))
    for position, author_id in enumerate(dict.fromkeys(form.author_ids)):
        session.add(BookAuthor(book_id=book.id, author_id=author_id, position=position))
    for category_id in dict.fromkeys(form.category_ids):
        session.add(BookCategory(book_id=book.id, category_id=category_id))
    for name in dict.fromkeys(tag.lower() for tag in form.tags):
        tag_slug = slugify(name)
        if not tag_slug:
            continue
        tag = await session.scalar(select(Tag).where(Tag.slug == tag_slug))
        if tag is None:
            tag = Tag(slug=tag_slug, name=name)
            session.add(tag)
            await session.flush()
        session.add(BookTag(book_id=book.id, tag_id=tag.id))
    for position, source in enumerate(form.sources):
        session.add(BookSource(book_id=book.id, position=position, **source.model_dump()))
    await session.flush()
    loaded = await _require_book(session, book.id)
    loaded.search_text = build_search_text(loaded)
    await session.flush()


_FIELDS = (
    "title", "original_title", "description", "language", "publication_year",
    "page_count", "isbn", "cover_url", "is_published",
)  # fmt: skip


async def create_book(session: AsyncSession, *, actor: User, form: BookForm) -> Book:
    await _check_references(session, form, None)
    book = Book(
        slug=await _unique_slug(session, Book, slugify(form.title)),
        **form.model_dump(include=set(_FIELDS)),
    )
    session.add(book)
    await session.flush()
    await _write_relations(session, book, form)
    await audit.record(
        session, AuditAction.BOOK_CREATED, actor_id=actor.id, target_type="book", target_id=book.id,
        meta={"title": book.title},
    )  # fmt: skip
    return await _require_book(session, book.id)


async def update_book(session: AsyncSession, *, actor: User, book_id: int, form: BookForm) -> Book:
    book = await _require_book(session, book_id)
    await _check_references(session, form, book_id)
    values = form.model_dump(include=set(_FIELDS))
    changed = sorted(key for key, value in values.items() if getattr(book, key) != value)
    for key, value in values.items():
        setattr(book, key, value)
    await _write_relations(session, book, form)
    await audit.record(
        session, AuditAction.BOOK_UPDATED, actor_id=actor.id, target_type="book", target_id=book_id,
        meta={"changed": changed},
    )  # fmt: skip
    return await _require_book(session, book_id)


# ───────────────────────────── Mualliflar ─────────────────────────────


class AuthorForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Annotated[str, StringConstraints(min_length=2, max_length=128)]
    years: Annotated[str, StringConstraints(max_length=48)] | None = None
    bio: Annotated[str, StringConstraints(max_length=5000)] | None = None


async def search_authors(session: AsyncSession, query: str, limit: int = 20) -> Sequence[Author]:
    stmt = select(Author).order_by(Author.name).limit(limit)
    key = normalize(query)
    if key:
        stmt = stmt.where(Author.search_text.ilike(_like(key)))
    return list((await session.execute(stmt)).scalars())


async def create_author(session: AsyncSession, *, actor: User, form: AuthorForm) -> Author:
    author = Author(
        slug=await _unique_slug(session, Author, slugify(form.name)),
        name=form.name,
        years=form.years or None,
        bio=form.bio or None,
        search_text=normalize(form.name),
    )
    session.add(author)
    await session.flush()
    await audit.record(
        session, AuditAction.AUTHOR_CREATED, actor_id=actor.id, target_type="author",
        target_id=author.id, meta={"name": author.name},
    )  # fmt: skip
    return author


# ───────────────────────────── Janrlar ─────────────────────────────


class CategoryForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Annotated[str, StringConstraints(min_length=2, max_length=128)]
    emoji: Annotated[str, StringConstraints(max_length=16)] = ""
    sort_order: int = Field(default=0, ge=0, le=10_000)
    is_active: bool = True


async def list_categories(session: AsyncSession) -> Sequence[Category]:
    rows = await session.execute(select(Category).order_by(Category.sort_order, Category.name))
    return list(rows.scalars())


async def save_category(
    session: AsyncSession, *, actor: User, form: CategoryForm, category_id: int | None = None
) -> Category:
    if category_id is None:
        category = Category(slug=await _unique_slug(session, Category, slugify(form.name)))
        session.add(category)
    else:
        found = await session.get(Category, category_id)
        if found is None:
            raise InvalidInputError("category not found")
        category = found
    category.name = form.name
    category.emoji = form.emoji
    category.sort_order = form.sort_order
    category.is_active = form.is_active
    await session.flush()
    await audit.record(
        session, AuditAction.CATEGORY_SAVED, actor_id=actor.id, target_type="category",
        target_id=category.id, meta=form.model_dump(),
    )  # fmt: skip
    return category
