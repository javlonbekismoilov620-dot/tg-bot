"""Barcha modellar shu yerda import qilinadi — Alembic metadata’ni to‘liq ko‘rishi uchun."""

from marifa.db.models.audit import AuditLog
from marifa.db.models.catalog import (
    Author,
    Book,
    BookAuthor,
    BookCategory,
    BookSource,
    BookTag,
    BookView,
    Publisher,
    SearchQuery,
    SourceKind,
    Tag,
)
from marifa.db.models.category import Category
from marifa.db.models.coin import CoinTransaction
from marifa.db.models.gamification import (
    DailyTaskCompletion,
    GoalCompletion,
    Purchase,
    UserAchievement,
    XpEvent,
)
from marifa.db.models.goal import ReadingGoal
from marifa.db.models.reading import ReadingLog, ShelfEntry, ShelfStatus
from marifa.db.models.user import AccountTombstone, User, UserFavoriteCategory

__all__ = [
    "AccountTombstone",
    "AuditLog",
    "Author",
    "Book",
    "BookAuthor",
    "BookCategory",
    "BookSource",
    "BookTag",
    "BookView",
    "Category",
    "CoinTransaction",
    "DailyTaskCompletion",
    "GoalCompletion",
    "Publisher",
    "Purchase",
    "ReadingGoal",
    "ReadingLog",
    "SearchQuery",
    "ShelfEntry",
    "ShelfStatus",
    "SourceKind",
    "Tag",
    "User",
    "UserAchievement",
    "UserFavoriteCategory",
    "XpEvent",
]
