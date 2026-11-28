"""Barcha modellar shu yerda import qilinadi — Alembic metadata’ni to‘liq ko‘rishi uchun."""

from marifa.db.models.audit import AuditLog
from marifa.db.models.category import Category
from marifa.db.models.coin import CoinTransaction
from marifa.db.models.goal import ReadingGoal
from marifa.db.models.user import AccountTombstone, User, UserFavoriteCategory

__all__ = [
    "AccountTombstone",
    "AuditLog",
    "Category",
    "CoinTransaction",
    "ReadingGoal",
    "User",
    "UserFavoriteCategory",
]
