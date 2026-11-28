"""Vaqt bilan ishlash yordamchilari. Bazada barcha vaqtlar UTC (timestamptz)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

UZ_MONTHS = (
    "yanvar",
    "fevral",
    "mart",
    "aprel",
    "may",
    "iyun",
    "iyul",
    "avgust",
    "sentabr",
    "oktabr",
    "noyabr",
    "dekabr",
)


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_local(moment: datetime, tz: ZoneInfo) -> datetime:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(tz)


def format_uz_date(value: date | datetime, tz: ZoneInfo | None = None) -> str:
    """O‘zbek tilidagi rasmiy sana formati: `2026-yil 28-noyabr`."""
    if isinstance(value, datetime) and tz is not None:
        value = to_local(value, tz)
    return f"{value.year}-yil {value.day}-{UZ_MONTHS[value.month - 1]}"


def format_uz_short(value: datetime, tz: ZoneInfo) -> str:
    """Qisqa format: `28-noyabr, 14:05`."""
    local = to_local(value, tz)
    return f"{local.day}-{UZ_MONTHS[local.month - 1]}, {local:%H:%M}"


def part_of_day(moment: datetime, tz: ZoneInfo) -> str:
    hour = to_local(moment, tz).hour
    if 5 <= hour < 11:
        return "morning"
    if 11 <= hour < 17:
        return "day"
    if 17 <= hour < 23:
        return "evening"
    return "night"


def local_today(tz: ZoneInfo) -> date:
    """Biznes-sana (masalan, Toshkent vaqti bo‘yicha bugun)."""
    return to_local(utcnow(), tz).date()
