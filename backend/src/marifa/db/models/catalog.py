"""Kutubxona katalogi: mualliflar, nashriyotlar, kitoblar, teglar, huquqiy manbalar."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from marifa.db.base import Base, CreatedAtMixin, TimestampMixin

if TYPE_CHECKING:
    from marifa.db.models.category import Category


class SourceKind(StrEnum):
    """Kitobga qonuniy kirish yo‘li."""

    PUBLIC_DOMAIN_FILE = "public_domain_file"  # jamoat mulkidagi asar fayli
    LICENSED_FILE = "licensed_file"  # huquq egasi ruxsati bilan fayl
    READ_ONLINE = "read_online"  # rasmiy onlayn o‘qish platformasi
    BUY = "buy"  # do‘kon yoki nashriyot sahifasi


class Author(TimestampMixin, Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    #: Hayot yillari matn ko‘rinishida: «1894–1938», «mil. avv. 428–348», «1947-yilda tug‘ilgan».
    years: Mapped[str | None] = mapped_column(String(48))
    bio: Mapped[str | None] = mapped_column(Text)
    photo_url: Mapped[str | None] = mapped_column(String(512))
    search_text: Mapped[str] = mapped_column(Text, nullable=False, server_default="")

    __table_args__ = (
        CheckConstraint("photo_url IS NULL OR photo_url LIKE 'https://%'", name="photo_https"),
        Index(
            "ix_authors_search_trgm",
            "search_text",
            postgresql_using="gin",
            postgresql_ops={"search_text": "gin_trgm_ops"},
        ),
    )


class Publisher(TimestampMixin, Base):
    __tablename__ = "publishers"
    __table_args__ = (
        CheckConstraint("website IS NULL OR website LIKE 'https://%'", name="website_https"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    website: Mapped[str | None] = mapped_column(String(512))


class Tag(CreatedAtMixin, Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)


class Book(TimestampMixin, Base):
    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint("page_count IS NULL OR page_count > 0", name="page_count_positive"),
        CheckConstraint(
            "publication_year IS NULL OR publication_year BETWEEN -3000 AND 2100",
            name="publication_year_range",
        ),
        CheckConstraint("cover_url IS NULL OR cover_url LIKE 'https://%'", name="cover_https"),
        CheckConstraint(
            "isbn IS NULL OR isbn ~ '^([0-9]{9}[0-9X]|97[89][0-9]{10})$'", name="isbn_format"
        ),
        Index(
            "ix_books_search_trgm",
            "search_text",
            postgresql_using="gin",
            postgresql_ops={"search_text": "gin_trgm_ops"},
        ),
        Index("ix_books_published_created", "is_published", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_title: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    #: Asarning asl tili (ISO 639-1), masalan `uz`, `ru`, `en`.
    language: Mapped[str | None] = mapped_column(String(8))
    publication_year: Mapped[int | None] = mapped_column(SmallInteger)
    #: Nashrga bog‘liq ma’lumotlar — aniq nashr ma’lum bo‘lgandagina to‘ldiriladi.
    page_count: Mapped[int | None] = mapped_column(Integer)
    isbn: Mapped[str | None] = mapped_column(String(13), unique=True)
    publisher_id: Mapped[int | None] = mapped_column(
        ForeignKey("publishers.id", ondelete="SET NULL"), index=True
    )
    cover_url: Mapped[str | None] = mapped_column(String(512))
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    #: `core.text_search.normalize` natijasi: nom, asl nom, mualliflar, teglar, janrlar.
    search_text: Mapped[str] = mapped_column(Text, nullable=False, server_default="")

    authors: Mapped[list[Author]] = relationship(
        secondary="book_authors", order_by="BookAuthor.position", lazy="raise"
    )
    categories: Mapped[list[Category]] = relationship(
        secondary="book_categories", order_by="Category.sort_order", lazy="raise"
    )
    tags: Mapped[list[Tag]] = relationship(secondary="book_tags", order_by="Tag.name", lazy="raise")
    publisher: Mapped[Publisher | None] = relationship(lazy="raise")
    sources: Mapped[list[BookSource]] = relationship(
        back_populates="book",
        lazy="raise",
        order_by="BookSource.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BookAuthor(Base):
    __tablename__ = "book_authors"

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")


class BookCategory(Base):
    __tablename__ = "book_categories"

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), primary_key=True, index=True
    )


class BookTag(Base):
    __tablename__ = "book_tags"

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class BookSource(TimestampMixin, Base):
    """Kitobni o‘qish yoki sotib olishning qonuniy manbai.

    Litsenziyalangan fayl huquq egasining ruxsati ko‘rsatilmasa saqlanmaydi (DB CHECK).
    """

    __tablename__ = "book_sources"
    __table_args__ = (
        CheckConstraint("url LIKE 'https://%'", name="url_https"),
        CheckConstraint(
            "kind IN ('public_domain_file', 'licensed_file', 'read_online', 'buy')",
            name="kind_allowed",
        ),
        CheckConstraint(
            "kind NOT IN ('public_domain_file', 'licensed_file') "
            "OR length(trim(coalesce(license_note, ''))) > 0",
            name="file_requires_license",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Tugmada ko‘rinadigan manba nomi, masalan «Nashriyot sayti».
    label: Mapped[str] = mapped_column(String(64), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    license_note: Mapped[str | None] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    book: Mapped[Book] = relationship(back_populates="sources", lazy="raise")


class BookView(Base):
    """Kitob sahifasining ko‘rilishi — foydalanuvchi va kun bo‘yicha bir marta.

    “Eng mashhurlari” (barcha vaqt) va “Trenddagi” (so‘nggi 7 kun) shu real ma’lumotdan
    hisoblanadi.
    """

    __tablename__ = "book_views"
    __table_args__ = (Index("ix_book_views_book_day", "book_id", "viewed_on"),)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    )
    viewed_on: Mapped[date] = mapped_column(Date, primary_key=True)


class SearchQuery(CreatedAtMixin, Base):
    """Qidiruv jurnali: “orqaga” navigatsiyasi va kontent jamoasi uchun (natijasiz so‘rovlar)."""

    __tablename__ = "search_queries"
    __table_args__ = (Index("ix_search_queries_created", text("created_at DESC")),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query: Mapped[str] = mapped_column(String(64), nullable=False)
    normalized: Mapped[str] = mapped_column(String(128), nullable=False)
    results_count: Mapped[int] = mapped_column(Integer, nullable=False)
