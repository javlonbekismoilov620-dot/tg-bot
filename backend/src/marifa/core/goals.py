"""Kitobxonlik maqsadlari: tayyor shablonlar va validatsiya qoidalari."""

from __future__ import annotations

from dataclasses import dataclass

from marifa.core.enums import GoalPeriod, GoalUnit


@dataclass(frozen=True, slots=True)
class GoalSpec:
    period: GoalPeriod
    unit: GoalUnit
    target: int
    preset_code: str | None = None


@dataclass(frozen=True, slots=True)
class GoalPreset:
    code: str
    spec: GoalSpec


GOAL_PRESETS: tuple[GoalPreset, ...] = (
    GoalPreset("week_1_book", GoalSpec(GoalPeriod.WEEK, GoalUnit.BOOKS, 1, "week_1_book")),
    GoalPreset("month_2_books", GoalSpec(GoalPeriod.MONTH, GoalUnit.BOOKS, 2, "month_2_books")),
    GoalPreset(
        "month_500_pages", GoalSpec(GoalPeriod.MONTH, GoalUnit.PAGES, 500, "month_500_pages")
    ),
    GoalPreset("year_12_books", GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 12, "year_12_books")),
    GoalPreset("year_24_books", GoalSpec(GoalPeriod.YEAR, GoalUnit.BOOKS, 24, "year_24_books")),
)

PRESETS_BY_CODE: dict[str, GoalPreset] = {preset.code: preset for preset in GOAL_PRESETS}

#: Shaxsiy maqsad uchun ruxsat etilgan oraliqlar (real hayotga mos chegaralar).
TARGET_LIMITS: dict[tuple[GoalPeriod, GoalUnit], tuple[int, int]] = {
    (GoalPeriod.DAY, GoalUnit.PAGES): (5, 500),
    (GoalPeriod.WEEK, GoalUnit.BOOKS): (1, 10),
    (GoalPeriod.MONTH, GoalUnit.BOOKS): (1, 30),
    (GoalPeriod.YEAR, GoalUnit.BOOKS): (1, 365),
    (GoalPeriod.WEEK, GoalUnit.PAGES): (10, 3_000),
    (GoalPeriod.MONTH, GoalUnit.PAGES): (10, 12_000),
    (GoalPeriod.YEAR, GoalUnit.PAGES): (100, 150_000),
}


def allowed_units(period: GoalPeriod) -> tuple[GoalUnit, ...]:
    """Kunlik maqsad faqat sahifalarda (kuniga kitob — real maqsad emas)."""
    return tuple(unit for unit in GoalUnit if (period, unit) in TARGET_LIMITS)


class GoalValidationError(ValueError):
    def __init__(self, low: int, high: int) -> None:
        super().__init__(f"target must be within [{low}, {high}]")
        self.low = low
        self.high = high


def validate_custom_goal(period: GoalPeriod, unit: GoalUnit, target: int) -> GoalSpec:
    if (period, unit) not in TARGET_LIMITS:
        raise GoalValidationError(0, 0)
    low, high = TARGET_LIMITS[(period, unit)]
    if not low <= target <= high:
        raise GoalValidationError(low, high)
    return GoalSpec(period=period, unit=unit, target=target)
