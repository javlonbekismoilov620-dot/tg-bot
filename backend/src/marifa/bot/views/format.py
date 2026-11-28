"""Ekranlar uchun umumiy formatlash yordamchilari."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from html import escape

from marifa.bot import texts
from marifa.core.enums import GoalPeriod, GoalUnit, OnboardingStep, ReadingInterest
from marifa.db.models import Category, ReadingGoal


def e(value: object) -> str:
    """Foydalanuvchi ma’lumotini HTML uchun xavfsiz qiladi."""
    return escape(str(value), quote=False)


def step_header(step: OnboardingStep) -> str:
    total = OnboardingStep.total()
    dots = "●" * step.value + "○" * (total - step.value)
    return texts.STEP_HEADER.format(dots=dots, step=step.value, total=total)


def goal_text(period: GoalPeriod | str, unit: GoalUnit | str, target: int) -> str:
    prefix = texts.PERIOD_GOAL_PREFIX[GoalPeriod(period)]
    template = texts.GOAL_BOOKS if GoalUnit(unit) is GoalUnit.BOOKS else texts.GOAL_PAGES
    return template.format(prefix=prefix, n=format_number(target))


def goal_or_empty(goal: ReadingGoal | None) -> str:
    if goal is None:
        return texts.GOAL_NOT_SET
    return goal_text(goal.period, goal.unit, goal.target)


def genres_text(categories: Sequence[Category]) -> str:
    if not categories:
        return texts.NOT_SELECTED
    return ", ".join(e(category.name) for category in categories)


def interests_text(codes: Iterable[str]) -> str:
    titles = []
    for code in codes:
        try:
            titles.append(texts.INTEREST_LABELS[ReadingInterest(code)][1])
        except ValueError:
            continue
    return ", ".join(titles) if titles else texts.NOT_SELECTED


def privacy_line(is_public: bool) -> str:
    return texts.PRIVACY_PUBLIC_LINE if is_public else texts.PRIVACY_PRIVATE_LINE


def progress_bar(percent: int, width: int = 10) -> str:
    percent = max(0, min(100, percent))
    filled = round(percent * width / 100)
    return "▰" * filled + "▱" * (width - filled)


def format_number(value: int) -> str:
    """Minglik ajratgich (bo‘linmas bo‘shliq) bilan: 12500 → `12 500`."""
    return f"{value:,}".replace(",", "\u00a0")


def signed(value: int) -> str:
    return f"+{format_number(value)}" if value > 0 else f"−{format_number(abs(value))}"
