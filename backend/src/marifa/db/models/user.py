from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    String,
    Text,
    Time,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from marifa.core.enums import UserRole
from marifa.db.base import Base, CreatedAtMixin, TimestampMixin

if TYPE_CHECKING:
    from marifa.db.models.category import Category
    from marifa.db.models.goal import ReadingGoal


class User(TimestampMixin, Base):
    """Platforma foydalanuvchisi. Telegram ID orqali aniqlanadi."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("coin_balance >= 0", name="coin_balance_non_negative"),
        CheckConstraint("xp >= 0", name="xp_non_negative"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)

    # Telegram’dan sinxronlanadigan ma’lumotlar
    username: Mapped[str | None] = mapped_column(String(32))
    first_name: Mapped[str] = mapped_column(String(64), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(64))
    language_code: Mapped[str | None] = mapped_column(String(16))

    # Foydalanuvchi tanlagan ma’lumotlar
    display_name: Mapped[str | None] = mapped_column(String(32))
    interests: Mapped[list[str]] = mapped_column(
        ARRAY(String(32)), nullable=False, server_default=text("'{}'::varchar[]")
    )

    # Ruxsatlar va holat
    role: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=UserRole.USER.value
    )
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    blocked_reason: Mapped[str | None] = mapped_column(Text)

    # Gamifikatsiya (kesh qiymatlar; haqiqat manbai — ledger)
    coin_balance: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    xp: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Maxfiylik
    is_profile_public: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    show_in_leaderboard: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # O‘qish eslatmalari (Toshkent vaqti bo‘yicha)
    reminder_time: Mapped[time | None] = mapped_column(Time)
    last_reminder_on: Mapped[date | None] = mapped_column(Date)
    #: Foydalanuvchi botni bloklagan bo‘lsa — xabar yuborilmaydi (eslatma, tarqatma).
    bot_blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Do‘stlarni taklif qilish
    referral_code: Mapped[str | None] = mapped_column(String(16), unique=True)
    referred_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    referral_rewarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Do‘kondan olingan bezaklar (kodlar `core/shop.py`da)
    profile_frame: Mapped[str | None] = mapped_column(String(32))
    profile_badge: Mapped[str | None] = mapped_column(String(32))

    favorite_categories: Mapped[list[Category]] = relationship(
        secondary="user_favorite_categories",
        order_by="Category.sort_order",
        lazy="raise",
    )
    goals: Mapped[list[ReadingGoal]] = relationship(
        back_populates="user", lazy="raise", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def role_enum(self) -> UserRole:
        return UserRole(self.role)

    @property
    def name(self) -> str:
        """Murojaat uchun ism: tanlangan ism, bo‘lmasa Telegram’dagi ism."""
        return self.display_name or self.first_name or "Kitobxon"

    @property
    def is_onboarded(self) -> bool:
        return self.onboarded_at is not None


class UserFavoriteCategory(CreatedAtMixin, Base):
    __tablename__ = "user_favorite_categories"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class AccountTombstone(Base):
    """O‘chirilgan hisoblarning anonim izi.

    Telegram ID saqlanmaydi — faqat maxfiy kalit bilan HMAC qilingan xeshi. Bu
    hisobni o‘chirib, qayta ochib ro‘yxatdan o‘tish bonusini qayta olishning oldini oladi.
    """

    __tablename__ = "account_tombstones"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    telegram_id_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
