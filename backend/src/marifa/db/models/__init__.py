"""Barcha modellar shu yerda import qilinadi — Alembic metadata’ni to‘liq ko‘rishi uchun."""

from marifa.db.models.audit import AuditLog
from marifa.db.models.broadcast import Broadcast, BroadcastStatus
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
from marifa.db.models.community import (
    Club,
    ClubMember,
    Marathon,
    MarathonParticipant,
    QuizAttempt,
    QuizQuestion,
    Report,
    ReportStatus,
    Review,
    ReviewStatus,
    ReviewVote,
)
from marifa.db.models.gamification import (
    DailyTaskCompletion,
    GoalCompletion,
    Purchase,
    UserAchievement,
    XpEvent,
)
from marifa.db.models.goal import ReadingGoal
from marifa.db.models.reading import ReadingLog, ShelfEntry, ShelfStatus
from marifa.db.models.recommendation import RecommendationItem, RecommendationRequest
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
    "Broadcast",
    "BroadcastStatus",
    "Category",
    "Club",
    "ClubMember",
    "CoinTransaction",
    "DailyTaskCompletion",
    "GoalCompletion",
    "Marathon",
    "MarathonParticipant",
    "Publisher",
    "Purchase",
    "QuizAttempt",
    "QuizQuestion",
    "ReadingGoal",
    "ReadingLog",
    "RecommendationItem",
    "RecommendationRequest",
    "Report",
    "ReportStatus",
    "Review",
    "ReviewStatus",
    "ReviewVote",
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
