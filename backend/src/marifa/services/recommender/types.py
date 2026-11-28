"""Tavsiyachi uchun umumiy turlar va provayder interfeysi."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol


class Want(StrEnum):
    FICTION = "fiction"
    KNOWLEDGE = "knowledge"
    GROWTH = "growth"
    ANY = "any"


class Topic(StrEnum):
    LOVE = "love"
    HISTORY = "history"
    PSYCHE = "psyche"
    MONEY = "money"
    SCIENCE = "science"
    ANY = "any"


class Length(StrEnum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    ANY = "any"


class Mood(StrEnum):
    LIGHT = "light"
    DEEP = "deep"
    ADVENTURE = "adventure"
    UPLIFTING = "uplifting"
    ANY = "any"


@dataclass(slots=True)
class Answers:
    """Foydalanuvchining 5 savolga javoblari."""

    want: Want = Want.ANY
    category_id: int | None = None
    topic: Topic = Topic.ANY
    topic_text: str | None = None  # “O‘zim yozaman” — erkin matn
    length: Length = Length.ANY
    mood: Mood = Mood.ANY

    def to_dict(self) -> dict[str, Any]:
        return {
            "want": self.want.value,
            "category_id": self.category_id,
            "topic": self.topic.value,
            "topic_text": self.topic_text,
            "length": self.length.value,
            "mood": self.mood.value,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Answers:
        def pick(enum, key):  # type: ignore[no-untyped-def]
            try:
                return enum(raw.get(key, "any"))
            except ValueError:
                return enum("any")

        category = raw.get("category_id")
        text = raw.get("topic_text")
        return cls(
            want=pick(Want, "want"),
            category_id=int(category) if isinstance(category, int) and category > 0 else None,
            topic=pick(Topic, "topic"),
            topic_text=str(text)[:120] if text else None,
            length=pick(Length, "length"),
            mood=pick(Mood, "mood"),
        )


@dataclass(frozen=True, slots=True)
class Candidate:
    book_id: int
    title: str
    authors: tuple[str, ...]
    author_ids: tuple[int, ...]
    year: int | None
    page_count: int | None
    category_ids: tuple[int, ...]
    categories: tuple[str, ...]
    tags: tuple[str, ...]
    description: str | None
    search_text: str
    rating_avg: float | None = None
    rating_count: int = 0


@dataclass(frozen=True, slots=True)
class ReaderProfile:
    interests: tuple[str, ...]
    favorite_category_ids: tuple[int, ...]
    favorite_categories: tuple[str, ...]
    recently_finished: tuple[str, ...] = field(default_factory=tuple)
    category_name: str | None = None  # tanlangan janr nomi (javoblardan)


@dataclass(frozen=True, slots=True)
class Pick:
    book_id: int
    reason: str


class RecommenderUnavailable(Exception):
    """Provayder javob bera olmadi (tarmoq, limit, rad etish, noto‘g‘ri javob)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Recommender(Protocol):
    name: str
    model: str | None

    async def recommend(
        self,
        profile: ReaderProfile,
        answers: Answers,
        candidates: Sequence[Candidate],
        *,
        limit: int,
    ) -> list[Pick]: ...
