"""Kitobxonlik darajalari (XP asosida)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Level:
    number: int
    emoji: str
    title: str
    min_xp: int


LEVELS: tuple[Level, ...] = (
    Level(1, "🌱", "Yangi kitobxon", 0),
    Level(2, "📖", "Havaskor kitobxon", 100),
    Level(3, "📚", "Faol kitobxon", 300),
    Level(4, "🦉", "Bilimdon", 700),
    Level(5, "🏛", "Kitobxon ustoz", 1_500),
    Level(6, "✨", "Ma’rifat elchisi", 3_000),
)


@dataclass(frozen=True, slots=True)
class LevelProgress:
    level: Level
    next_level: Level | None
    xp: int

    @property
    def percent_to_next(self) -> int:
        if self.next_level is None:
            return 100
        span = self.next_level.min_xp - self.level.min_xp
        return int((self.xp - self.level.min_xp) * 100 / span)


def level_for_xp(xp: int) -> LevelProgress:
    xp = max(xp, 0)
    current = LEVELS[0]
    next_level: Level | None = None
    for index, level in enumerate(LEVELS):
        if xp >= level.min_xp:
            current = level
            next_level = LEVELS[index + 1] if index + 1 < len(LEVELS) else None
    return LevelProgress(level=current, next_level=next_level, xp=xp)
