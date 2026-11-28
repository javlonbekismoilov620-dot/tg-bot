from __future__ import annotations

from sqlalchemy import Boolean, Identity, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from marifa.db.base import Base, TimestampMixin


class Category(TimestampMixin, Base):
    """Kitob kategoriyasi (janr)."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    emoji: Mapped[str] = mapped_column(String(16), nullable=False, server_default="")
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    @property
    def label(self) -> str:
        return f"{self.emoji} {self.name}".strip()
