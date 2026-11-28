"""Kitob tavsiyalari jurnali: so‘rov javoblari, qaysi provayder ishlagani, natijalar va sabablar."""

from __future__ import annotations

from typing import Any

from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from marifa.db.base import Base, CreatedAtMixin


class RecommendationRequest(CreatedAtMixin, Base):
    __tablename__ = "recommendation_requests"
    __table_args__ = (
        Index("ix_recommendation_requests_user_created", "user_id", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    #: `anthropic` yoki `rules` (AI ishlamasa yoki sozlanmagan bo‘lsa).
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str | None] = mapped_column(String(64))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    #: AI ishlamay qoidaviy tavsiyaga o‘tilgan bo‘lsa — sababi (foydalanuvchiga ko‘rsatilmaydi).
    fallback_reason: Mapped[str | None] = mapped_column(String(64))


class RecommendationItem(Base):
    __tablename__ = "recommendation_items"

    request_id: Mapped[int] = mapped_column(
        ForeignKey("recommendation_requests.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
