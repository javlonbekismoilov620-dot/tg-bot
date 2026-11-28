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
    profile_frame: str | None = None
    profile_badge: str | None = None
    reminder_time: str | None = None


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
    #: Tilning o‘zbekcha nomi (bot bilan bir xil), masalan «arab tili».
    language_name: str | None = None
    page_count: int | None
    isbn: str | None
    publisher: str | None
    categories: list[CategoryOut]
    tags: list[str]
    sources: list[SourceOut]
    viewers: int
    readers: int = 0
    reading_now: int = 0
    rating_avg: float | None = None
    rating_count: int = 0
    my_status: str | None = None
    my_rating: int | None = None
    my_favorite: bool = False
    my_current_page: int = 0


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


class ShelfEntryOut(BaseModel):
    book: BookSummaryOut
    status: str
    is_favorite: bool
    current_page: int
    rating: int | None
    note: str | None
    started_at: datetime | None
    finished_at: datetime | None


class ShelfUpdateOut(ShelfEntryOut):
    #: Shu amal uchun berilgan mukofotlar (tanga, XP, yutuq, vazifa) — foydalanuvchiga ko‘rsatiladi.
    notices: list[str] = []


class ShelfPageOut(BaseModel):
    items: list[ShelfEntryOut]
    page: int
    pages: int
    total: int
    counts: dict[str, int]


class ShelfUpdateIn(BaseModel):
    status: str | None = None
    is_favorite: bool | None = None
    rating: int | None = None
    note: str | None = None


class ReadingLogIn(BaseModel):
    book_id: int | None = None
    pages: int = 0
    minutes: int = 0


class ReadingLogOut(BaseModel):
    pages_today: int
    notices: list[str]


class GoalProgressOut(BaseModel):
    period: str
    unit: str
    target: int
    current: int
    percent: int
    done: bool


class StreakOut(BaseModel):
    current: int
    best: int
    read_today: bool


class StatsOut(BaseModel):
    range: str
    start: str | None
    end: str | None
    pages: int
    minutes: int
    books_finished: int
    reading_days: int
    top_category: str | None
    streak: StreakOut
    series: list[int]
    goals: list[GoalProgressOut]
