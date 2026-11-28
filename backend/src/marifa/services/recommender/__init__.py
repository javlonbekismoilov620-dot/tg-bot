"""AI kitob tavsiyachisi: provayder almashtiriladigan arxitektura (Claude yoki qoidaviy)."""

from marifa.services.recommender.service import (
    LIMIT,
    REPEAT_WINDOW,
    RecommendedBook,
    Result,
    ai_provider,
    daily_pick,
    last_request,
    load,
    recently_recommended,
    recommend,
    was_recommended,
)
from marifa.services.recommender.types import (
    Answers,
    Length,
    Mood,
    Pick,
    Recommender,
    RecommenderUnavailable,
    Topic,
    Want,
)

__all__ = [
    "LIMIT",
    "REPEAT_WINDOW",
    "Answers",
    "Length",
    "Mood",
    "Pick",
    "RecommendedBook",
    "Recommender",
    "RecommenderUnavailable",
    "Result",
    "Topic",
    "Want",
    "ai_provider",
    "daily_pick",
    "last_request",
    "load",
    "recently_recommended",
    "recommend",
    "was_recommended",
]
