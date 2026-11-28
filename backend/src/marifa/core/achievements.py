"""Yutuqlar (badge’lar): nomi, darajasi, ochilish sharti."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Tier(StrEnum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    DIAMOND = "diamond"


TIER_REWARDS: dict[Tier, tuple[int, int]] = {
    # daraja: (tanga, XP)
    Tier.BRONZE: (20, 30),
    Tier.SILVER: (50, 75),
    Tier.GOLD: (100, 150),
    Tier.DIAMOND: (250, 400),
}


class Metric(StrEnum):
    VERIFIED_BOOKS = "verified_books"  # o‘qish dalili bilan tugatilgan kitoblar
    TOTAL_PAGES = "total_pages"
    STREAK = "streak"
    REVIEWS = "reviews"
    YEARLY_GOALS = "yearly_goals"


@dataclass(frozen=True, slots=True)
class Achievement:
    code: str
    emoji: str
    title: str
    description: str
    tier: Tier
    metric: Metric
    threshold: int


ACHIEVEMENTS: tuple[Achievement, ...] = (
    Achievement("first_book", "📘", "Ilk kitob", "Birinchi kitobni o‘qib tugating", Tier.BRONZE, Metric.VERIFIED_BOOKS, 1),
    Achievement("books_5", "📚", "Beshta kitob", "5 ta kitobni o‘qib tugating", Tier.BRONZE, Metric.VERIFIED_BOOKS, 5),
    Achievement("books_10", "🏅", "O‘nta kitob", "10 ta kitobni o‘qib tugating", Tier.SILVER, Metric.VERIFIED_BOOKS, 10),
    Achievement("books_50", "🥇", "Ellikta kitob", "50 ta kitobni o‘qib tugating", Tier.GOLD, Metric.VERIFIED_BOOKS, 50),
    Achievement("books_100", "💎", "Yuzta kitob", "100 ta kitobni o‘qib tugating", Tier.DIAMOND, Metric.VERIFIED_BOOKS, 100),
    Achievement("streak_7", "🔥", "7 kunlik olov", "7 kun ketma-ket kitob o‘qing", Tier.BRONZE, Metric.STREAK, 7),
    Achievement("streak_30", "🌋", "30 kunlik kitobxonlik", "30 kun ketma-ket kitob o‘qing", Tier.GOLD, Metric.STREAK, 30),
    Achievement("first_review", "✍️", "Birinchi sharh", "Kitobga ommaviy sharh yozing", Tier.BRONZE, Metric.REVIEWS, 1),
    Achievement("pages_1000", "📄", "Ming sahifa", "Jami 1000 sahifa o‘qing", Tier.SILVER, Metric.TOTAL_PAGES, 1_000),
    Achievement("yearly_goal", "🎯", "Yillik marra", "Yillik kitobxonlik maqsadini bajaring", Tier.GOLD, Metric.YEARLY_GOALS, 1),
)  # fmt: skip

BY_CODE: dict[str, Achievement] = {a.code: a for a in ACHIEVEMENTS}
