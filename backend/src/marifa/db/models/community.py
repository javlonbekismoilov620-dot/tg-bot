"""Hamjamiyat: sharhlar, ovozlar, shikoyatlar, viktorinalar, klublar, marafonlar."""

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
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from marifa.db.base import Base, CreatedAtMixin, TimestampMixin


class ReviewStatus(StrEnum):
    PUBLISHED = "published"
    HIDDEN = "hidden"  # moderator qarori yoki shikoyatlar chegarasi


class Review(TimestampMixin, Base):
    """Kitobga ommaviy sharh. Bir kitobxon — bir kitobga bitta sharh (tahrirlanadi)."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "book_id"),
        CheckConstraint("rating IS NULL OR rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint("status IN ('published', 'hidden')", name="status_allowed"),
        CheckConstraint("helpful_count >= 0 AND reports_count >= 0", name="counters_non_negative"),
        Index("ix_reviews_book_status", "book_id", "status", text("helpful_count DESC")),
        Index("ix_reviews_created", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="published")
    helpful_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    reports_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    @property
    def is_visible(self) -> bool:
        return self.status == ReviewStatus.PUBLISHED


class ReviewVote(CreatedAtMixin, Base):
    __tablename__ = "review_votes"

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class ReportStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"  # kontent yashirildi
    DISMISSED = "dismissed"  # shikoyat asossiz


class Report(CreatedAtMixin, Base):
    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint("reporter_id", "target_type", "target_id"),
        CheckConstraint("status IN ('open', 'resolved', 'dismissed')", name="status_allowed"),
        Index("ix_reports_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    reporter_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="open")
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class QuizQuestion(CreatedAtMixin, Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (
        CheckConstraint("correct_index BETWEEN 0 AND 3", name="correct_index_range"),
        CheckConstraint("jsonb_array_length(options) = 4", name="four_options"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    topic: Mapped[str] = mapped_column(String(32), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    correct_index: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)
    book_id: Mapped[int | None] = mapped_column(ForeignKey("books.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class QuizAttempt(Base):
    """Bitta viktorina (kunlik/haftalik) — bitta urinish. Javoblar bazada: bot qayta ishga
    tushsa ham davom etish mumkin."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (UniqueConstraint("user_id", "quiz_key"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    quiz_key: Mapped[str] = mapped_column(String(32), nullable=False)
    question_ids: Mapped[list[int]] = mapped_column(JSONB, nullable=False)
    answers: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    correct: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def total(self) -> int:
        return len(self.question_ids)

    @property
    def is_finished(self) -> bool:
        return self.finished_at is not None


class Club(TimestampMixin, Base):
    __tablename__ = "clubs"
    __table_args__ = (
        CheckConstraint(
            "telegram_url IS NULL OR telegram_url LIKE 'https://t.me/%'", name="telegram_url"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    telegram_url: Mapped[str | None] = mapped_column(String(255))
    current_book_id: Mapped[int | None] = mapped_column(ForeignKey("books.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class ClubMember(Base):
    __tablename__ = "club_members"

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Marathon(TimestampMixin, Base):
    """Kitobxonlik marafoni: belgilangan muddatda sahifa yoki kitob marrasi."""

    __tablename__ = "marathons"
    __table_args__ = (
        CheckConstraint("ends_on >= starts_on", name="dates_order"),
        CheckConstraint("target > 0", name="target_positive"),
        CheckConstraint("reward_coins BETWEEN 0 AND 1000", name="reward_range"),
        CheckConstraint("unit IN ('pages', 'books')", name="unit_allowed"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    target: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)
    reward_coins: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class MarathonParticipant(Base):
    __tablename__ = "marathon_participants"

    marathon_id: Mapped[int] = mapped_column(
        ForeignKey("marathons.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


__all__ = [
    "Club",
    "ClubMember",
    "Marathon",
    "MarathonParticipant",
    "QuizAttempt",
    "QuizQuestion",
    "Report",
    "ReportStatus",
    "Review",
    "ReviewStatus",
    "ReviewVote",
]
