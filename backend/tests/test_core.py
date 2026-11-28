from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from marifa.bot.views.format import format_number, goal_text, progress_bar, signed, step_header
from marifa.core.enums import GoalPeriod, GoalUnit, OnboardingStep, UserRole
from marifa.core.goals import GOAL_PRESETS, GoalValidationError, validate_custom_goal
from marifa.core.levels import LEVELS, level_for_xp
from marifa.core.security import telegram_id_fingerprint
from marifa.core.timeutils import format_uz_date, part_of_day
from marifa.core.validation import normalize_display_name, parse_positive_int

TZ = ZoneInfo("Asia/Tashkent")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Javlonbek", "Javlonbek"),
        ("  O‘tkir   Hoshimov ", "O‘tkir Hoshimov"),
        ("Ma’ruf", "Ma’ruf"),
        ("Anna-Mariya", "Anna-Mariya"),
        ("Абдулла", "Абдулла"),
        ("O'tkir", "O'tkir"),
    ],
)
def test_display_name_valid(raw: str, expected: str) -> None:
    assert normalize_display_name(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["A", "", "Ali123", "🦊", "<b>Ali</b>", "a" * 33, "Ali--Vali", "@ali", "Ali_", "-Ali"],
)
def test_display_name_invalid(raw: str) -> None:
    assert normalize_display_name(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12", 12),
        (" 1 000 ", 1000),
        ("0", None),
        ("-5", None),
        ("abc", None),
        ("12.5", None),
        ("99999999", None),
        ("٣", None),
    ],
)
def test_parse_positive_int(raw: str, expected: int | None) -> None:
    assert parse_positive_int(raw) == expected


def test_custom_goal_limits() -> None:
    spec = validate_custom_goal(GoalPeriod.YEAR, GoalUnit.BOOKS, 20)
    assert (spec.period, spec.unit, spec.target) == (GoalPeriod.YEAR, GoalUnit.BOOKS, 20)
    with pytest.raises(GoalValidationError) as exc:
        validate_custom_goal(GoalPeriod.WEEK, GoalUnit.BOOKS, 11)
    assert (exc.value.low, exc.value.high) == (1, 10)
    with pytest.raises(GoalValidationError):
        validate_custom_goal(GoalPeriod.WEEK, GoalUnit.PAGES, 5)


def test_presets_match_product_spec() -> None:
    labels = [goal_text(p.spec.period, p.spec.unit, p.spec.target) for p in GOAL_PRESETS]
    assert labels == [
        "Haftasiga 1 ta kitob",
        "Oyiga 2 ta kitob",
        "Oyiga 500 sahifa",
        "Yiliga 12 ta kitob",
        "Yiliga 24 ta kitob",
    ]


def test_levels() -> None:
    assert level_for_xp(0).level.number == 1
    assert level_for_xp(-10).xp == 0
    progress = level_for_xp(150)
    assert progress.level.number == 2
    assert progress.next_level is not None and progress.next_level.number == 3
    assert progress.percent_to_next == 25
    top = level_for_xp(10**6)
    assert top.level == LEVELS[-1] and top.next_level is None and top.percent_to_next == 100


def test_role_hierarchy() -> None:
    assert UserRole.SUPERADMIN.at_least(UserRole.ADMIN)
    assert UserRole.ADMIN.at_least(UserRole.MODERATOR)
    assert not UserRole.USER.at_least(UserRole.MODERATOR)
    assert not UserRole.MODERATOR.at_least(UserRole.ADMIN)


def test_uzbek_dates() -> None:
    assert format_uz_date(date(2026, 11, 28)) == "2026-yil 28-noyabr"
    # 2026-12-31 20:00 UTC → Toshkentda 2027-yil 1-yanvar
    assert format_uz_date(datetime(2026, 12, 31, 20, 0, tzinfo=UTC), TZ) == "2027-yil 1-yanvar"


@pytest.mark.parametrize(
    ("utc_hour", "expected"),
    [(2, "morning"), (8, "day"), (14, "evening"), (20, "night")],
)
def test_part_of_day_uses_tashkent_time(utc_hour: int, expected: str) -> None:
    assert part_of_day(datetime(2026, 11, 28, utc_hour, tzinfo=UTC), TZ) == expected


def test_formatting_helpers() -> None:
    assert format_number(12500) == "12 500"
    assert signed(50) == "+50" and signed(-5) == "−5"
    assert progress_bar(33) == "▰▰▰▱▱▱▱▱▱▱"
    assert progress_bar(150) == "▰" * 10
    assert "●●○○○" in step_header(OnboardingStep.INTERESTS)
    assert "2/5" in step_header(OnboardingStep.INTERESTS)


def test_fingerprint_is_keyed_and_stable() -> None:
    a = telegram_id_fingerprint(1, "key-one")
    assert a == telegram_id_fingerprint(1, "key-one")
    assert a != telegram_id_fingerprint(1, "key-two")
    assert a != telegram_id_fingerprint(2, "key-one")
    assert "1" not in a or len(a) == 64
