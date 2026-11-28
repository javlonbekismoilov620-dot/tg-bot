"""Javon, o‘qish qaydlari va statistika API (faqat avtorizatsiyadan o‘tgan foydalanuvchi uchun)."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status

from marifa.api.deps import CurrentUserDep, SessionDep, SettingsDep
from marifa.api.routers.catalog import _summary
from marifa.api.schemas import (
    GoalProgressOut,
    ReadingLogIn,
    ReadingLogOut,
    ShelfEntryOut,
    ShelfPageOut,
    ShelfUpdateIn,
    ShelfUpdateOut,
    StatsOut,
    StreakOut,
)
from marifa.core.timeutils import local_today
from marifa.db.models import ShelfEntry, ShelfStatus
from marifa.services import catalog, goals, reading_stats, rewards, shelf
from marifa.services.events import Event
from marifa.services.exceptions import InvalidInputError
from marifa.services.reading_stats import StatsRange
from marifa.services.shelf import ShelfSection

router = APIRouter(prefix="/api/v1", tags=["reading"])


def _entry_out(entry: ShelfEntry, book) -> ShelfEntryOut:  # type: ignore[no-untyped-def]
    return ShelfEntryOut(
        book=_summary(book),
        status=entry.status,
        is_favorite=entry.is_favorite,
        current_page=entry.current_page,
        rating=entry.rating,
        note=entry.note,
        started_at=entry.started_at,
        finished_at=entry.finished_at,
    )


def _bad_request(detail: str) -> HTTPException:
    return HTTPException(422, detail)


@router.get("/shelf", response_model=ShelfPageOut)
async def list_shelf(
    current: CurrentUserDep,
    session: SessionDep,
    section: ShelfSection = ShelfSection.READING,
    page: Annotated[int, Query(ge=0, le=10_000)] = 0,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> ShelfPageOut:
    result = await shelf.list_section(
        session, current.user.id, section, page=page, page_size=page_size
    )
    counts = await shelf.section_counts(session, current.user.id)
    return ShelfPageOut(
        items=[_entry_out(item.entry, item.book) for item in result.items],
        page=result.page,
        pages=result.pages,
        total=result.total,
        counts={key.value: value for key, value in counts.items()},
    )


@router.put("/shelf/{book_id}", response_model=ShelfUpdateOut)
async def update_shelf(
    book_id: int,
    body: ShelfUpdateIn,
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> ShelfUpdateOut:
    user = current.user
    today = local_today(settings.tz)
    events: list[Event] = []
    try:
        if body.status is not None:
            change = await shelf.set_status(
                session, user_id=user.id, book_id=book_id, status=ShelfStatus(body.status)
            )
            events += change.events
        if body.is_favorite is not None:
            entry = await shelf.get_entry(session, user.id, book_id)
            if entry is None or entry.is_favorite != body.is_favorite:
                await shelf.toggle_favorite(session, user_id=user.id, book_id=book_id)
        if body.rating is not None:
            await shelf.rate(session, user_id=user.id, book_id=book_id, rating=body.rating)
        if body.note is not None:
            change = await shelf.set_note(
                session, user_id=user.id, book_id=book_id, note=body.note, today=today
            )
            events += change.events
    except ValueError as exc:
        raise _bad_request("invalid status") from exc
    except InvalidInputError as exc:
        raise _bad_request(str(exc)) from exc

    outcome = await rewards.process(session, user, events, today=today, tz=settings.tz)
    entry = await shelf.get_entry(session, user.id, book_id)
    book = await catalog.get_book(session, book_id)
    if entry is None or book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not on shelf")
    return ShelfUpdateOut(**_entry_out(entry, book).model_dump(), notices=outcome.notices)


@router.delete("/shelf/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_shelf(book_id: int, current: CurrentUserDep, session: SessionDep) -> None:
    await shelf.remove(session, user_id=current.user.id, book_id=book_id)


@router.post("/reading-logs", response_model=ReadingLogOut, status_code=status.HTTP_201_CREATED)
async def create_reading_log(
    body: ReadingLogIn, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> ReadingLogOut:
    today = local_today(settings.tz)
    try:
        change = await shelf.log_reading(
            session,
            user_id=current.user.id,
            book_id=body.book_id,
            pages=body.pages,
            minutes=body.minutes,
            today=today,
        )
    except InvalidInputError as exc:
        raise _bad_request(str(exc)) from exc
    outcome = await rewards.process(
        session, current.user, change.events, today=today, tz=settings.tz
    )
    return ReadingLogOut(
        pages_today=await shelf.pages_on(session, current.user.id, today),
        notices=outcome.notices,
    )


@router.get("/stats", response_model=StatsOut)
async def read_stats(
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
    range: Literal["week", "month", "year", "all"] = "week",
) -> StatsOut:
    today = local_today(settings.tz)
    summary = await reading_stats.summary(
        session, current.user.id, StatsRange(range), today, settings.tz
    )
    progress = [
        await reading_stats.goal_progress(session, goal, today, settings.tz)
        for goal in await goals.list_active(session, current.user.id)
    ]
    return StatsOut(
        range=summary.range.value,
        start=summary.period.start.isoformat() if summary.period else None,
        end=summary.period.end.isoformat() if summary.period else None,
        pages=summary.pages,
        minutes=summary.minutes,
        books_finished=summary.books_finished,
        reading_days=summary.reading_days,
        top_category=summary.top_category,
        streak=StreakOut(
            current=summary.streak.current,
            best=summary.streak.best,
            read_today=summary.streak.read_today,
        ),
        series=list(summary.series),
        goals=[
            GoalProgressOut(
                period=p.goal.period,
                unit=p.goal.unit,
                target=p.target,
                current=p.current,
                percent=p.percent,
                done=p.done,
            )
            for p in progress
        ],
    )
