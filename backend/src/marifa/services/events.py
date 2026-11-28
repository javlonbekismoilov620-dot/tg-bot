"""Domen hodisalari: servislar qaytaradi, gamifikatsiya (mukofot, marra, yutuq) qayta ishlaydi.

Hodisalar shu tranzaksiya ichida qayta ishlanadi — mukofot va asosiy amal bir vaqtda saqlanadi
yoki ikkalasi ham bekor bo‘ladi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class BookFinished:
    user_id: int
    book_id: int
    verified: bool = False


@dataclass(frozen=True, slots=True)
class ReadingLogged:
    user_id: int
    book_id: int | None
    day: date
    pages: int
    minutes: int
    log_id: int = 0


@dataclass(frozen=True, slots=True)
class BookViewed:
    user_id: int
    book_id: int
    day: date


@dataclass(frozen=True, slots=True)
class NoteWritten:
    user_id: int
    book_id: int
    day: date


@dataclass(frozen=True, slots=True)
class GoalsChecked:
    user_id: int
    day: date


@dataclass(frozen=True, slots=True)
class ReviewPublished:
    user_id: int
    book_id: int
    review_id: int
    day: date


@dataclass(frozen=True, slots=True)
class ReviewMarkedHelpful:
    author_id: int
    review_id: int
    helpful_votes: int


@dataclass(frozen=True, slots=True)
class QuizCompleted:
    user_id: int
    quiz_key: str
    correct: int
    total: int
    day: date


Event = (
    BookFinished
    | ReadingLogged
    | BookViewed
    | NoteWritten
    | GoalsChecked
    | ReviewPublished
    | ReviewMarkedHelpful
    | QuizCompleted
)
