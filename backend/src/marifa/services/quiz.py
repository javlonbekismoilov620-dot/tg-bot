"""Viktorinalar: kunlik (5 savol) va haftalik (10 savol). Hamma uchun bir xil savollar — adolatli."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.timeutils import utcnow
from marifa.db.models import QuizAttempt, QuizQuestion
from marifa.services.events import Event, QuizCompleted
from marifa.services.exceptions import InvalidInputError


class QuizKind(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"


SIZES = {QuizKind.DAILY: 5, QuizKind.WEEKLY: 10}


def quiz_key(kind: QuizKind, today: date) -> str:
    if kind is QuizKind.DAILY:
        return f"daily:{today.isoformat()}"
    iso = today.isocalendar()
    return f"weekly:{iso.year}-W{iso.week:02d}"


async def _pick(session: AsyncSession, key: str, size: int) -> list[int]:
    ids = sorted(
        (await session.execute(select(QuizQuestion.id).where(QuizQuestion.is_active))).scalars()
    )
    if not ids:
        raise InvalidInputError("no questions")
    # Kalitdan barqaror urug‘ — shu kuni/haftada hamma bir xil savollarni oladi.
    seed = int(hashlib.sha256(key.encode()).hexdigest()[:16], 16)
    return random.Random(seed).sample(ids, min(size, len(ids)))  # noqa: S311 — kriptografik emas


async def get_attempt(session: AsyncSession, user_id: int, key: str) -> QuizAttempt | None:
    return (
        await session.execute(
            select(QuizAttempt).where(QuizAttempt.user_id == user_id, QuizAttempt.quiz_key == key)
        )
    ).scalar_one_or_none()


async def start(session: AsyncSession, user_id: int, kind: QuizKind, today: date) -> QuizAttempt:
    key = quiz_key(kind, today)
    attempt = await get_attempt(session, user_id, key)
    if attempt is not None:
        return attempt
    await session.execute(
        insert(QuizAttempt)
        .values(user_id=user_id, quiz_key=key, question_ids=await _pick(session, key, SIZES[kind]))
        .on_conflict_do_nothing()
    )
    attempt = await get_attempt(session, user_id, key)
    if attempt is None:  # pragma: no cover — INSERT … ON CONFLICT dan keyin bo‘lishi mumkin emas
        raise InvalidInputError("attempt not created")
    return attempt


async def current_question(session: AsyncSession, attempt: QuizAttempt) -> QuizQuestion | None:
    index = len(attempt.answers)
    if index >= attempt.total:
        return None
    return await session.get(QuizQuestion, attempt.question_ids[index])


@dataclass(frozen=True, slots=True)
class AnswerResult:
    question: QuizQuestion
    chosen: int
    correct: bool
    finished: bool
    events: list[Event]


async def answer(
    session: AsyncSession, attempt: QuizAttempt, *, index: int, option: int, today: date
) -> AnswerResult:
    """Javob beradi. `index` — savol tartib raqami (eski tugmani qayta bosishdan himoya)."""
    if attempt.is_finished or index != len(attempt.answers) or not 0 <= option <= 3:
        raise InvalidInputError("stale answer")
    question = await current_question(session, attempt)
    if question is None:
        raise InvalidInputError("no question")
    is_correct = option == question.correct_index
    attempt.answers = [*attempt.answers, option]
    attempt.correct += int(is_correct)
    events: list[Event] = []
    finished = len(attempt.answers) >= attempt.total
    if finished:
        attempt.finished_at = utcnow()
        events.append(
            QuizCompleted(attempt.user_id, attempt.quiz_key, attempt.correct, attempt.total, today)
        )
    await session.flush()
    return AnswerResult(question, option, is_correct, finished, events)


@dataclass(frozen=True, slots=True)
class QuizStats:
    finished: int
    correct: int
    answered: int


async def user_stats(session: AsyncSession, user_id: int) -> QuizStats:
    row = (
        await session.execute(
            select(
                func.count(QuizAttempt.id),
                func.coalesce(func.sum(QuizAttempt.correct), 0),
                func.coalesce(func.sum(func.jsonb_array_length(QuizAttempt.answers)), 0),
            ).where(QuizAttempt.user_id == user_id, QuizAttempt.finished_at.is_not(None))
        )
    ).one()
    return QuizStats(finished=row[0], correct=int(row[1]), answered=int(row[2]))


# ───────────────────────────── Savollar importi ─────────────────────────────


async def import_questions(session: AsyncSession, data: dict, *, update: bool = False) -> int:  # type: ignore[type-arg]
    """JSON’dan savollarni qo‘shadi (slug bo‘yicha, standart — faqat yangilari). Qo‘shilganlar soni."""
    from marifa.db.models import Book

    existing = {q.slug: q for q in (await session.execute(select(QuizQuestion))).scalars()}
    books = {b.slug: b.id for b in (await session.execute(select(Book))).scalars()}
    created = 0
    for item in data.get("questions", []):
        options = item["options"]
        if len(options) != 4 or not 0 <= item["correct_index"] <= 3:
            raise InvalidInputError(f"{item['slug']}: 4 ta variant va to‘g‘ri javob indeksi kerak")
        fields = {
            "topic": item["topic"],
            "question": item["question"],
            "options": options,
            "correct_index": item["correct_index"],
            "explanation": item.get("explanation"),
            "book_id": books.get(item.get("book", "")),
        }
        question = existing.get(item["slug"])
        if question is None:
            session.add(QuizQuestion(slug=item["slug"], **fields))
            created += 1
        elif update:
            for key, value in fields.items():
                setattr(question, key, value)
    await session.flush()
    return created
