"""Domen enumlari.

Bazada ular oddiy VARCHAR sifatida saqlanadi (native PG ENUM emas) — yangi qiymat
qo‘shish uchun migratsiya talab qilinmaydi, tekshiruv esa Python darajasida bo‘ladi.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum


class UserRole(StrEnum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"
    SUPERADMIN = "superadmin"

    @property
    def rank(self) -> int:
        return _ROLE_RANK[self]

    def at_least(self, other: UserRole) -> bool:
        return self.rank >= other.rank


_ROLE_RANK = {
    UserRole.USER: 0,
    UserRole.MODERATOR: 10,
    UserRole.ADMIN: 20,
    UserRole.SUPERADMIN: 30,
}


class ReadingInterest(StrEnum):
    """Foydalanuvchi kitoblardan nimani izlashi (tavsiyalar uchun signal)."""

    KNOWLEDGE = "knowledge"
    SELF_GROWTH = "self_growth"
    RELAX = "relax"
    CAREER = "career"
    INSPIRATION = "inspiration"
    SPIRITUAL = "spiritual"


class GoalPeriod(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class GoalUnit(StrEnum):
    BOOKS = "books"
    PAGES = "pages"


class CoinReason(StrEnum):
    """Kitob tangasi tranzaksiyasi sababi. Har bir harakat ledger’da qayd etiladi."""

    SIGNUP_BONUS = "signup_bonus"
    ADMIN_ADJUSTMENT = "admin_adjustment"
    BOOK_FINISHED = "book_finished"
    DAILY_GOAL = "daily_goal"
    WEEKLY_GOAL = "weekly_goal"
    MONTHLY_GOAL = "monthly_goal"
    YEARLY_GOAL = "yearly_goal"
    DAILY_TASK = "daily_task"
    ACHIEVEMENT = "achievement"
    QUALITY_REVIEW = "quality_review"
    QUIZ = "quiz"
    REFERRAL = "referral"
    MARATHON = "marathon"
    RECOMMENDED_BOOK = "recommended_book"
    EVENT = "event"
    PURCHASE = "purchase"


class AuditAction(StrEnum):
    ROLE_GRANTED = "user.role_granted"
    ACCOUNT_DELETED = "user.account_deleted"
    COINS_ADJUSTED = "coins.adjusted"
    CONTENT_MODERATED = "content.moderated"
    USER_BLOCKED = "user.blocked"
    USER_UNBLOCKED = "user.unblocked"
    BOOK_CREATED = "book.created"
    BOOK_UPDATED = "book.updated"
    BROADCAST_SENT = "broadcast.sent"
    BROADCAST_CREATED = "broadcast.created"
    BROADCAST_CANCELLED = "broadcast.cancelled"
    AUTHOR_CREATED = "author.created"
    CATEGORY_SAVED = "category.saved"
    CLUB_CREATED = "club.created"
    MARATHON_CREATED = "marathon.created"
    QUIZ_SAVED = "quiz.saved"


class OnboardingStep(IntEnum):
    NAME = 1
    INTERESTS = 2
    GENRES = 3
    GOAL = 4
    PRIVACY = 5

    @classmethod
    def total(cls) -> int:
        return len(cls)
