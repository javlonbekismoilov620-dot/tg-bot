from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class CategoryOut(BaseModel):
    id: int
    slug: str
    name: str
    emoji: str


class GoalOut(BaseModel):
    period: str
    unit: str
    target: int
    preset_code: str | None


class LevelOut(BaseModel):
    number: int
    title: str
    emoji: str
    xp: int
    next_level_xp: int | None
    percent_to_next: int


class MeOut(BaseModel):
    id: int
    telegram_id: int
    name: str
    username: str | None
    photo_url: str | None
    role: str
    is_onboarded: bool
    coin_balance: int
    level: LevelOut
    interests: list[str]
    favorite_categories: list[CategoryOut]
    goal: GoalOut | None
    is_profile_public: bool
    show_in_leaderboard: bool
    member_since: datetime


class HealthOut(BaseModel):
    status: str
    database: str | None = None
