"""Shaxsiy javon va o‘qish jurnali."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from marifa.db.base import Base, CreatedAtMixin, TimestampMixin


class ShelfStatus(StrEnum):
    WANT = "want"  # O‘qimoqchiman
    READING = "reading"  # Hozir o‘qiyapman
    FINISHED = "finished"  # Tugatdim
    LATER = "later"  # Keyinroq o‘qiyman


#: Bir kunlik maksimal qayd (real hayotga mos chegara; reyting firibgarligiga qarshi).
MAX_PAGES_PER_LOG = 1_000
MAX_MINUTES_PER_LOG = 600
MAX_NOTE_LENGTH = 2_000


class ShelfEntry(TimestampMixin, Base):
    __tablename__ = "shelf_entries"
    __table_args__ = (
        UniqueConstraint("user_id", "book_id"),
        CheckConstraint(
            "status IN ('want', 'reading', 'finished', 'later')", name="status_allowed"
        ),
        CheckConstraint("current_page >= 0", name="current_page_non_negative"),
        CheckConstraint("rating IS NULL OR rating BETWEEN 1 AND 5", name="rating_range"),
        Index("ix_shelf_entries_user_status", "user_id", "status", text("updated_at DESC")),
        Index("ix_shelf_entries_book_status", "book_id", "status"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    current_page: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    #: Shaxsiy qayd — faqat egasiga ko‘rinadi (ommaviy sharhlar — alohida, Sprint 5).
    note: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    #: Tugatish o‘qish dalili bilan (qaydlar yoki kamida 1 kun “o‘qiyapman”) — faqat shundagina
    #: tanga va yutuqlar beriladi. Ro‘yxatni to‘ldirish (avval o‘qilgan kitoblar) statistikada qoladi.
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))

    @property
    def status_enum(self) -> ShelfStatus:
        return ShelfStatus(self.status)


class ReadingLog(CreatedAtMixin, Base):
    """O‘qish qaydi: kun, sahifalar, daqiqalar. Kitob katalogda bo‘lmasligi ham mumkin."""

    __tablename__ = "reading_logs"
    __table_args__ = (
        CheckConstraint(f"pages BETWEEN 0 AND {MAX_PAGES_PER_LOG}", name="pages_range"),
        CheckConstraint(f"minutes BETWEEN 0 AND {MAX_MINUTES_PER_LOG}", name="minutes_range"),
        CheckConstraint("pages > 0 OR minutes > 0", name="not_empty"),
        Index("ix_reading_logs_user_day", "user_id", "logged_on"),
        Index("ix_reading_logs_day", "logged_on"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    book_id: Mapped[int | None] = mapped_column(
        ForeignKey("books.id", ondelete="SET NULL"), index=True
    )
    logged_on: Mapped[date] = mapped_column(Date, nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    minutes: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
