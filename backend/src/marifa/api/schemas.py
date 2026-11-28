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


class AuthorRefOut(BaseModel):
    id: int
    name: str


class BookSummaryOut(BaseModel):
    id: int
    slug: str
    title: str
    authors: list[AuthorRefOut]
    publication_year: int | None
    cover_url: str | None


class SourceOut(BaseModel):
    kind: str
    label: str
    url: str


class BookDetailOut(BookSummaryOut):
    original_title: str | None
    description: str | None
    language: str | None
    page_count: int | None
    isbn: str | None
    publisher: str | None
    categories: list[CategoryOut]
    tags: list[str]
    sources: list[SourceOut]
    viewers: int


class AuthorOut(BaseModel):
    id: int
    slug: str
    name: str
    years: str | None
    books: int


class AuthorDetailOut(BaseModel):
    id: int
    slug: str
    name: str
    years: str | None
    bio: str | None
    photo_url: str | None
    books: list[BookSummaryOut]


class BookPageOut(BaseModel):
    items: list[BookSummaryOut]
    page: int
    pages: int
    total: int


class AuthorPageOut(BaseModel):
    items: list[AuthorOut]
    page: int
    pages: int
    total: int


class CategoryWithCountOut(CategoryOut):
    book_count: int
