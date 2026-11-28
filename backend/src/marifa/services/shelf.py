"""Shaxsiy kitob javoni: holatlar, sevimlilar, baho, shaxsiy qayd, o‘qish jurnali."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import StrEnum

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from marifa.core.timeutils import utcnow
from marifa.db.models import Book, ReadingLog, ShelfEntry, ShelfStatus
from marifa.db.models.reading import MAX_MINUTES_PER_LOG, MAX_NOTE_LENGTH, MAX_PAGES_PER_LOG
from marifa.services.catalog import PAGE_SIZE, Page
from marifa.services.events import BookFinished, Event, NoteWritten, ReadingLogged
from marifa.services.exceptions import InvalidInputError


class ShelfSection(StrEnum):
    READING = "reading"
    WANT = "want"
    FINISHED = "finished"
    LATER = "later"
    FAVORITES = "favorites"


#: Javon bo‘limlarining ko‘rsatilish tartibi.
SECTIONS: tuple[ShelfSection, ...] = (
    ShelfSection.READING,
    ShelfSection.WANT,
    ShelfSection.FINISHED,
    ShelfSection.LATER,
    ShelfSection.FAVORITES,
)


@dataclass(slots=True)
class ShelfChange:
    entry: ShelfEntry | None
    events: list[Event] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class BookReaderStats:
    readers: int  # tugatganlar
    reading_now: int
    rating_avg: float | None
    rating_count: int


async def get_entry(session: AsyncSession, user_id: int, book_id: int) -> ShelfEntry | None:
    return (
        await session.execute(
            select(ShelfEntry).where(ShelfEntry.user_id == user_id, ShelfEntry.book_id == book_id)
        )
    ).scalar_one_or_none()


async def _book(session: AsyncSession, book_id: int) -> Book:
    book = await session.get(Book, book_id)
    if book is None or not book.is_published:
        raise InvalidInputError("book not found")
    return book


async def _get_or_create(
    session: AsyncSession, user_id: int, book_id: int, status: ShelfStatus
) -> tuple[ShelfEntry, bool]:
    entry = await get_entry(session, user_id, book_id)
    if entry is not None:
        return entry, False
    entry = ShelfEntry(user_id=user_id, book_id=book_id, status=status.value)
    session.add(entry)
    await session.flush()
    return entry, True


async def set_status(
    session: AsyncSession, *, user_id: int, book_id: int, status: ShelfStatus
) -> ShelfChange:
    book = await _book(session, book_id)
    entry, created = await _get_or_create(session, user_id, book_id, status)
    # Yangi yozuvda “oldingi holat” yo‘q: to‘g‘ridan-to‘g‘ri «Tugatdim» ham tugatish hisoblanadi.
    previous = None if created else entry.status
    entry.status = status.value
    now = utcnow()
    events: list[Event] = []
    if status is ShelfStatus.READING and entry.started_at is None:
        entry.started_at = now
    if status is ShelfStatus.FINISHED and previous != ShelfStatus.FINISHED:
        entry.verified = await _has_reading_evidence(session, entry, now)
        entry.finished_at = now
        entry.started_at = entry.started_at or now
        if book.page_count:
            entry.current_page = book.page_count
        # Mukofot idempotent — qayta “tugatish” ikkinchi marta mukofot bermaydi.
        events.append(BookFinished(user_id=user_id, book_id=book_id, verified=entry.verified))
    await session.flush()
    return ShelfChange(entry=entry, events=events)


async def _has_reading_evidence(session: AsyncSession, entry: ShelfEntry, now: datetime) -> bool:
    """O‘qish dalili: shu kitob bo‘yicha qayd yoki kamida 1 kun “o‘qiyapman” holatida bo‘lgani."""
    if entry.started_at is not None and now - entry.started_at >= timedelta(days=1):
        return True
    logs = await session.scalar(
        select(func.count(ReadingLog.id)).where(
            ReadingLog.user_id == entry.user_id, ReadingLog.book_id == entry.book_id
        )
    )
    return bool(logs)


async def toggle_favorite(session: AsyncSession, *, user_id: int, book_id: int) -> ShelfEntry:
    await _book(session, book_id)
    entry, created = await _get_or_create(session, user_id, book_id, ShelfStatus.WANT)
    entry.is_favorite = True if created else not entry.is_favorite
    await session.flush()
    return entry


async def rate(session: AsyncSession, *, user_id: int, book_id: int, rating: int) -> ShelfEntry:
    if not 1 <= rating <= 5:
        raise InvalidInputError("rating must be 1..5")
    entry = await get_entry(session, user_id, book_id)
    if entry is None or entry.status != ShelfStatus.FINISHED:
        raise InvalidInputError("only finished books can be rated")
    entry.rating = rating
    await session.flush()
    return entry


async def set_note(
    session: AsyncSession, *, user_id: int, book_id: int, note: str, today: date
) -> ShelfChange:
    text = note.strip()
    if not text:
        raise InvalidInputError("empty note")
    if len(text) > MAX_NOTE_LENGTH:
        raise InvalidInputError("note too long")
    await _book(session, book_id)
    entry, _ = await _get_or_create(session, user_id, book_id, ShelfStatus.READING)
    entry.note = text
    await session.flush()
    return ShelfChange(
        entry=entry, events=[NoteWritten(user_id=user_id, book_id=book_id, day=today)]
    )


async def remove(session: AsyncSession, *, user_id: int, book_id: int) -> None:
    await session.execute(
        delete(ShelfEntry).where(ShelfEntry.user_id == user_id, ShelfEntry.book_id == book_id)
    )


async def log_reading(
    session: AsyncSession,
    *,
    user_id: int,
    book_id: int | None,
    pages: int,
    minutes: int,
    today: date,
) -> ShelfChange:
    if not (0 <= pages <= MAX_PAGES_PER_LOG and 0 <= minutes <= MAX_MINUTES_PER_LOG):
        raise InvalidInputError("out of range")
    if pages == 0 and minutes == 0:
        raise InvalidInputError("empty log")

    entry: ShelfEntry | None = None
    events: list[Event] = []
    if book_id is not None:
        book = await _book(session, book_id)
        entry, _ = await _get_or_create(session, user_id, book_id, ShelfStatus.READING)
        if entry.status in (ShelfStatus.WANT, ShelfStatus.LATER):
            entry.status = ShelfStatus.READING.value
        entry.started_at = entry.started_at or utcnow()
        new_page = entry.current_page + pages
        entry.current_page = min(new_page, book.page_count) if book.page_count else new_page

    log = ReadingLog(
        user_id=user_id, book_id=book_id, logged_on=today, pages=pages, minutes=minutes
    )
    session.add(log)
    await session.flush()
    events.append(
        ReadingLogged(
            user_id=user_id, book_id=book_id, day=today, pages=pages, minutes=minutes, log_id=log.id
        )
    )
    return ShelfChange(entry=entry, events=events)


async def pages_on(session: AsyncSession, user_id: int, day: date) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(ReadingLog.pages), 0)).where(
            ReadingLog.user_id == user_id, ReadingLog.logged_on == day
        )
    )
    return int(value or 0)


# ───────────────────────────── Ko‘rinishlar ─────────────────────────────


def _section_filter(section: ShelfSection):  # type: ignore[no-untyped-def]
    if section is ShelfSection.FAVORITES:
        return ShelfEntry.is_favorite.is_(True)
    return ShelfEntry.status == section.value


async def section_counts(session: AsyncSession, user_id: int) -> dict[ShelfSection, int]:
    row = (
        await session.execute(
            select(
                *(
                    func.count(ShelfEntry.id).filter(_section_filter(section))
                    for section in SECTIONS
                )
            )
            .join(Book, Book.id == ShelfEntry.book_id)
            .where(ShelfEntry.user_id == user_id, Book.is_published)
        )
    ).one()
    return dict(zip(SECTIONS, row, strict=True))


@dataclass(frozen=True, slots=True)
class ShelfItem:
    entry: ShelfEntry
    book: Book


async def list_section(
    session: AsyncSession,
    user_id: int,
    section: ShelfSection,
    *,
    page: int = 0,
    page_size: int = PAGE_SIZE,
) -> Page[ShelfItem]:
    base = (
        select(ShelfEntry, Book)
        .join(Book, Book.id == ShelfEntry.book_id)
        .where(ShelfEntry.user_id == user_id, Book.is_published, _section_filter(section))
    )
    total = int(await session.scalar(select(func.count()).select_from(base.subquery())) or 0)
    pages = max(1, -(-total // page_size))
    page = max(0, min(page, pages - 1))
    order = (
        (ShelfEntry.finished_at.desc().nulls_last(),)
        if section is ShelfSection.FINISHED
        else (ShelfEntry.updated_at.desc(),)
    )
    rows = await session.execute(
        base.order_by(*order, ShelfEntry.id.desc())
        .offset(page * page_size)
        .limit(page_size)
        .options(selectinload(Book.authors))
    )
    items = [ShelfItem(entry=entry, book=book) for entry, book in rows.all()]
    return Page(items=items, page=page, page_size=page_size, total=total)


async def reading_now(session: AsyncSession, user_id: int, limit: int = 8) -> Sequence[ShelfItem]:
    return (await list_section(session, user_id, ShelfSection.READING, page_size=limit)).items


async def book_reader_stats(session: AsyncSession, book_id: int) -> BookReaderStats:
    row = (
        await session.execute(
            select(
                func.count(ShelfEntry.id).filter(ShelfEntry.status == ShelfStatus.FINISHED),
                func.count(ShelfEntry.id).filter(ShelfEntry.status == ShelfStatus.READING),
                func.avg(ShelfEntry.rating),
                func.count(ShelfEntry.rating),
            ).where(ShelfEntry.book_id == book_id)
        )
    ).one()
    return BookReaderStats(
        readers=row[0],
        reading_now=row[1],
        rating_avg=float(row[2]) if row[2] is not None else None,
        rating_count=row[3],
    )
