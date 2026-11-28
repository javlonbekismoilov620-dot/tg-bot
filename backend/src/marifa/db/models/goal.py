from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from marifa.core.enums import GoalPeriod, GoalUnit
from marifa.db.base import Base, CreatedAtMixin

if TYPE_CHECKING:
    from marifa.db.models.user import User


class ReadingGoal(CreatedAtMixin, Base):
    """Kitobxonlik maqsadi (marra).

    Maqsadlar takrorlanuvchi: progress joriy davr oynasida (hafta/oy/yil, Toshkent
    vaqti bilan) hisoblanadi. Bir foydalanuvchida bir xil davr va o‘lchov birligidagi
    faqat bitta faol maqsad bo‘lishi mumkin.
    """

    __tablename__ = "reading_goals"
    __table_args__ = (
        CheckConstraint("target > 0", name="target_positive"),
        Index(
            "uq_reading_goals_active_user_period_unit",
            "user_id",
            "period",
            "unit",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period: Mapped[str] = mapped_column(String(16), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    target: Mapped[int] = mapped_column(Integer, nullable=False)
    preset_code: Mapped[str | None] = mapped_column(String(32))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="goals", lazy="raise")

    @property
    def period_enum(self) -> GoalPeriod:
        return GoalPeriod(self.period)

    @property
    def unit_enum(self) -> GoalUnit:
        return GoalUnit(self.unit)
