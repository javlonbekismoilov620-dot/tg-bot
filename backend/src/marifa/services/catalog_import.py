"""Katalogni JSON fayldan import qilish (kontent jamoasi uchun; admin panel — Sprint 8).

Standart rejim — faqat yangi yozuvlarni qo‘shadi (slug bo‘yicha), mavjudlariga tegmaydi:
shuning uchun har deploy’da qayta ishga tushirish xavfsiz va admin tahrirlari saqlanadi.
`update=True` bo‘lsa mavjud yozuvlar fayldagi qiymatlar bilan yangilanadi.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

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
    Publisher,
    SourceKind,
    Tag,
)
from marifa.services.catalog import build_search_text

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=160)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
HttpsUrl = Annotated[str, StringConstraints(pattern=r"^https://\S+$", max_length=1024)]

LANGUAGES = {
    "uz", "ru", "en", "es", "fr", "de", "it", "pt", "ar", "fa", "tr", "el", "la", "ky", "kk",
    "tg", "zh", "ja", "he",
}  # fmt: skip


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AuthorIn(_Model):
    slug: Slug
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=128)]
    years: Annotated[str, StringConstraints(max_length=48)] | None = None
    bio: Text | None = None
    photo_url: HttpsUrl | None = None


class PublisherIn(_Model):
    slug: Slug
    name: Text
    website: HttpsUrl | None = None


class SourceIn(_Model):
    kind: SourceKind
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)]
    url: HttpsUrl
    license_note: Annotated[str, StringConstraints(max_length=255)] | None = None

    @field_validator("license_note")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() or None if value else None

    @model_validator(mode="after")
    def _file_requires_license(self) -> SourceIn:
        if self.kind in {SourceKind.PUBLIC_DOMAIN_FILE, SourceKind.LICENSED_FILE} and not (
            self.license_note
        ):
            raise ValueError("fayl manbasi uchun license_note majburiy (mualliflik huquqi)")
        return self


class BookIn(_Model):
    slug: Slug
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    original_title: Annotated[str, StringConstraints(max_length=255)] | None = None
    authors: list[Slug] = Field(min_length=1, max_length=10)
    categories: list[Slug] = Field(min_length=1, max_length=5)
    tags: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)]
    ] = Field(default_factory=list, max_length=10)
    description: Text | None = None
    language: str | None = None
    publication_year: int | None = Field(default=None, ge=-3000, le=2100)
    page_count: int | None = Field(default=None, gt=0, le=20_000)
    isbn: str | None = None
    publisher: Slug | None = None
    cover_url: HttpsUrl | None = None
    sources: list[SourceIn] = Field(default_factory=list, max_length=10)

    @field_validator("language")
    @classmethod
    def _language(cls, value: str | None) -> str | None:
        if value is not None and value not in LANGUAGES:
            raise ValueError(f"noma’lum til kodi: {value}")
        return value

    @field_validator("isbn")
    @classmethod
    def _isbn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_isbn(value)
        if normalized is None:
            raise ValueError(f"ISBN noto‘g‘ri (nazorat raqami mos emas): {value}")
        return normalized


class CatalogIn(_Model):
    authors: list[AuthorIn] = Field(default_factory=list)
    publishers: list[PublisherIn] = Field(default_factory=list)
    books: list[BookIn] = Field(default_factory=list)


@dataclass(slots=True)
class ImportReport:
    authors_created: int = 0
    authors_updated: int = 0
    publishers_created: int = 0
    books_created: int = 0
    books_updated: int = 0
    books_skipped: int = 0


class CatalogImportError(ValueError):
    pass


def load_catalog_file(path: Path) -> CatalogIn:
    return CatalogIn.model_validate(json.loads(path.read_text(encoding="utf-8")))


async def import_catalog(
    session: AsyncSession, catalog: CatalogIn, *, update: bool = False
) -> ImportReport:
    report = ImportReport()

    authors = {a.slug: a for a in (await session.execute(select(Author))).scalars()}
    for item in catalog.authors:
        existing = authors.get(item.slug)
        if existing is None:
            author = Author(**item.model_dump(), search_text=normalize(item.name))
            session.add(author)
            authors[item.slug] = author
            report.authors_created += 1
        elif update:
            for key, value in item.model_dump(exclude={"slug"}).items():
                setattr(existing, key, value)
            existing.search_text = normalize(item.name)
            report.authors_updated += 1

    publishers = {p.slug: p for p in (await session.execute(select(Publisher))).scalars()}
    for item in catalog.publishers:
        if item.slug not in publishers:
            publisher = Publisher(**item.model_dump())
            session.add(publisher)
            publishers[item.slug] = publisher
            report.publishers_created += 1
    await session.flush()

    categories = {c.slug: c for c in (await session.execute(select(Category))).scalars()}
    tags = {t.slug: t for t in (await session.execute(select(Tag))).scalars()}
    existing_books = {b.slug: b for b in (await session.execute(select(Book))).scalars()}

    for item in catalog.books:
        missing = [s for s in item.authors if s not in authors]
        missing += [s for s in item.categories if s not in categories]
        if item.publisher and item.publisher not in publishers:
            missing.append(item.publisher)
        if missing:
            raise CatalogImportError(f"{item.slug}: noma’lum havola(lar): {', '.join(missing)}")

        book = existing_books.get(item.slug)
        if book is not None and not update:
            report.books_skipped += 1
            continue

        fields = item.model_dump(
            include={
                "title", "original_title", "description", "language",
                "publication_year", "page_count", "isbn", "cover_url",
            }
        )  # fmt: skip
        fields["publisher_id"] = publishers[item.publisher].id if item.publisher else None

        if book is None:
            book = Book(slug=item.slug, **fields)
            session.add(book)
            await session.flush()
            report.books_created += 1
        else:
            for key, value in fields.items():
                setattr(book, key, value)
            for table in (BookAuthor, BookCategory, BookTag, BookSource):
                await session.execute(delete(table).where(table.book_id == book.id))
            report.books_updated += 1

        for position, slug in enumerate(dict.fromkeys(item.authors)):
            session.add(BookAuthor(book_id=book.id, author_id=authors[slug].id, position=position))
        for slug in dict.fromkeys(item.categories):
            session.add(BookCategory(book_id=book.id, category_id=categories[slug].id))
        for name in dict.fromkeys(item.tags):
            tag_slug = slugify(name)
            tag = tags.get(tag_slug)
            if tag is None:
                tag = Tag(slug=tag_slug, name=name.lower())
                session.add(tag)
                await session.flush()
                tags[tag_slug] = tag
            session.add(BookTag(book_id=book.id, tag_id=tag.id))
        for position, source in enumerate(item.sources):
            session.add(BookSource(book_id=book.id, position=position, **source.model_dump()))
        await session.flush()

        loaded = (
            await session.execute(
                select(Book)
                .where(Book.id == book.id)
                .options(
                    selectinload(Book.authors),
                    selectinload(Book.tags),
                    selectinload(Book.categories),
                )
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        loaded.search_text = build_search_text(loaded)

    await session.flush()
    return report
