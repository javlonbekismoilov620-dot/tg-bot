"""Hamjamiyat API: reytinglar, profillar, sharhlar, viktorina, klublar, marafonlar, taklif."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from marifa.api.deps import CurrentUserDep, SessionDep, SettingsDep
from marifa.core.shop import decorated_name
from marifa.core.timeutils import local_today
from marifa.services import clubs, leaderboard, quiz, readers, referral, reviews, rewards
from marifa.services.exceptions import InvalidInputError
from marifa.services.leaderboard import Metric
from marifa.services.quiz import QuizKind
from marifa.services.reading_stats import period_for
from marifa.services.reviews import ReviewRejected

router = APIRouter(prefix="/api/v1", tags=["community"])


class ReaderOut(BaseModel):
    id: int
    name: str
    xp: int


class LeaderRowOut(BaseModel):
    rank: int
    reader: ReaderOut
    value: int


class LeaderboardOut(BaseModel):
    metric: str
    period: str
    rows: list[LeaderRowOut]
    me: LeaderRowOut | None


class PublicProfileOut(BaseModel):
    reader: ReaderOut
    books: int
    pages: int
    achievements: int
    reviews: int
    recent: list[str]


class ReviewOut(BaseModel):
    id: int
    author: ReaderOut
    rating: int | None
    text: str
    helpful: int
    voted: bool
    is_mine: bool
    created_at: datetime


class ReviewPageOut(BaseModel):
    items: list[ReviewOut]
    page: int
    pages: int
    total: int


class ReviewIn(BaseModel):
    text: str


class ReportIn(BaseModel):
    reason: Literal["spam", "abuse", "spoiler", "other"]


class QuizStateOut(BaseModel):
    key: str
    index: int
    total: int
    correct: int
    finished: bool
    question: str | None
    options: list[str] | None


class AnswerIn(BaseModel):
    index: int
    option: int


class AnswerOut(BaseModel):
    correct: bool
    correct_index: int
    explanation: str | None
    state: QuizStateOut
    notices: list[str]


class ClubOut(BaseModel):
    id: int
    name: str
    description: str | None
    members: int
    telegram_url: str | None
    is_member: bool


class MarathonOut(BaseModel):
    id: int
    title: str
    description: str | None
    unit: str
    target: int
    starts_on: date
    ends_on: date
    reward_coins: int
    participants: int
    joined: bool
    progress: int
    completed: bool


class ReferralOut(BaseModel):
    code: str
    link: str | None
    invited: int
    active: int
    earned: int


def _reader(user) -> ReaderOut:  # type: ignore[no-untyped-def]
    return ReaderOut(
        id=user.id,
        name=decorated_name(user.name, user.profile_frame, user.profile_badge),
        xp=user.xp,
    )


# ───────────────────────────── Reyting va profillar ─────────────────────────────


@router.get("/leaderboards/{metric}", response_model=LeaderboardOut)
async def read_leaderboard(
    metric: Metric,
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
    period: Literal["week", "month", "year"] = "week",
) -> LeaderboardOut:
    window = period_for(period, local_today(settings.tz))
    rows = await leaderboard.top(session, metric, window, settings.tz)
    me = await leaderboard.position(session, current.user.id, metric, window, settings.tz)
    return LeaderboardOut(
        metric=metric.value,
        period=period,
        rows=[LeaderRowOut(rank=r.rank, reader=_reader(r.user), value=r.value) for r in rows],
        me=LeaderRowOut(rank=me.rank, reader=_reader(me.user), value=me.value) if me else None,
    )


@router.get("/readers/{user_id}", response_model=PublicProfileOut)
async def read_reader(
    user_id: int, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> PublicProfileOut:
    profile = await readers.public_profile(session, user_id, settings.tz)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "profile is private or missing")
    return PublicProfileOut(
        reader=_reader(profile.user),
        books=profile.books,
        pages=profile.pages,
        achievements=profile.achievements,
        reviews=profile.reviews,
        recent=[b.title for b in profile.recent],
    )


# ───────────────────────────── Sharhlar ─────────────────────────────


@router.get("/books/{book_id}/reviews", response_model=ReviewPageOut)
async def list_reviews(
    book_id: int,
    current: CurrentUserDep,
    session: SessionDep,
    page: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> ReviewPageOut:
    result = await reviews.list_for_book(session, book_id, current.user.id, page=page, page_size=10)
    return ReviewPageOut(
        items=[
            ReviewOut(
                id=i.review.id, author=_reader(i.author), rating=i.review.rating,
                text=i.review.text, helpful=i.review.helpful_count, voted=i.voted,
                is_mine=i.review.user_id == current.user.id, created_at=i.review.created_at,
            )
            for i in result.items
        ],
        page=result.page,
        pages=result.pages,
        total=result.total,
    )  # fmt: skip


@router.post("/books/{book_id}/reviews", status_code=status.HTTP_201_CREATED)
async def write_review(
    book_id: int,
    body: ReviewIn,
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> dict[str, object]:
    today = local_today(settings.tz)
    try:
        review, events = await reviews.publish(
            session, user=current.user, book_id=book_id, text=body.text, today=today,
            day_start=datetime.combine(today, time.min, tzinfo=settings.tz),
        )  # fmt: skip
    except ReviewRejected as exc:
        raise HTTPException(422, exc.reason) from exc
    outcome = await rewards.process(session, current.user, events, today=today, tz=settings.tz)
    return {"id": review.id, "created": bool(events), "notices": outcome.notices}


@router.delete("/books/{book_id}/reviews", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(book_id: int, current: CurrentUserDep, session: SessionDep) -> None:
    await reviews.remove_own(session, current.user.id, book_id)


@router.post("/reviews/{review_id}/vote")
async def vote_review(
    review_id: int, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> dict[str, int]:
    try:
        review, events = await reviews.toggle_helpful(
            session, review_id=review_id, voter_id=current.user.id
        )
    except InvalidInputError as exc:
        raise HTTPException(422, str(exc)) from exc
    today = local_today(settings.tz)
    await rewards.process(session, current.user, events, today=today, tz=settings.tz)
    return {"helpful": review.helpful_count}


@router.post("/reviews/{review_id}/report")
async def report_review(
    review_id: int, body: ReportIn, current: CurrentUserDep, session: SessionDep
) -> dict[str, bool]:
    try:
        created = await reviews.report(
            session, review_id=review_id, reporter_id=current.user.id, reason=body.reason
        )
    except InvalidInputError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"created": created}


# ───────────────────────────── Viktorina ─────────────────────────────


async def _quiz_state(session, attempt) -> QuizStateOut:  # type: ignore[no-untyped-def]
    question = await quiz.current_question(session, attempt)
    return QuizStateOut(
        key=attempt.quiz_key,
        index=len(attempt.answers),
        total=attempt.total,
        correct=attempt.correct,
        finished=attempt.is_finished,
        question=question.question if question else None,
        options=list(question.options) if question else None,
    )


@router.get("/quiz/{kind}", response_model=QuizStateOut)
async def read_quiz(
    kind: QuizKind, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> QuizStateOut:
    try:
        attempt = await quiz.start(session, current.user.id, kind, local_today(settings.tz))
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no questions") from exc
    return await _quiz_state(session, attempt)


@router.post("/quiz/{kind}/answer", response_model=AnswerOut)
async def answer_quiz(
    kind: QuizKind,
    body: AnswerIn,
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> AnswerOut:
    today = local_today(settings.tz)
    attempt = await quiz.start(session, current.user.id, kind, today)
    try:
        result = await quiz.answer(
            session, attempt, index=body.index, option=body.option, today=today
        )
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "stale answer") from exc
    outcome = await rewards.process(
        session, current.user, result.events, today=today, tz=settings.tz
    )
    return AnswerOut(
        correct=result.correct,
        correct_index=result.question.correct_index,
        explanation=result.question.explanation,
        state=await _quiz_state(session, attempt),
        notices=outcome.notices,
    )


# ───────────────────────────── Klublar va marafonlar ─────────────────────────────


@router.get("/clubs", response_model=list[ClubOut])
async def list_clubs(current: CurrentUserDep, session: SessionDep) -> list[ClubOut]:
    return [
        ClubOut(
            id=row.club.id, name=row.club.name, description=row.club.description,
            members=row.members, telegram_url=row.club.telegram_url,
            is_member=await clubs.is_member(session, row.club.id, current.user.id),
        )
        for row in await clubs.list_clubs(session)
    ]  # fmt: skip


@router.post("/clubs/{club_id}/membership")
async def toggle_club(
    club_id: int, current: CurrentUserDep, session: SessionDep
) -> dict[str, bool]:
    try:
        member = await clubs.toggle_membership(session, club_id, current.user.id)
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "club not found") from exc
    return {"is_member": member}


async def _marathon_out(session, marathon, user_id, tz) -> MarathonOut:  # type: ignore[no-untyped-def]
    entry = await clubs.participant(session, marathon.id, user_id)
    return MarathonOut(
        id=marathon.id, title=marathon.title, description=marathon.description,
        unit=marathon.unit, target=marathon.target, starts_on=marathon.starts_on,
        ends_on=marathon.ends_on, reward_coins=marathon.reward_coins,
        participants=await clubs.participants_count(session, marathon.id),
        joined=entry is not None,
        progress=await clubs.progress(session, marathon, user_id, tz) if entry else 0,
        completed=bool(entry and entry.completed_at),
    )  # fmt: skip


@router.get("/marathons", response_model=list[MarathonOut])
async def list_marathons(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> list[MarathonOut]:
    items = await clubs.list_marathons(session, local_today(settings.tz))
    return [await _marathon_out(session, m, current.user.id, settings.tz) for m in items]


@router.post("/marathons/{marathon_id}/join", response_model=MarathonOut)
async def join_marathon(
    marathon_id: int, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> MarathonOut:
    marathon = await clubs.get_marathon(session, marathon_id)
    if marathon is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "marathon not found")
    try:
        await clubs.join(session, marathon, current.user.id, local_today(settings.tz))
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "marathon finished") from exc
    return await _marathon_out(session, marathon, current.user.id, settings.tz)


@router.get("/me/referral", response_model=ReferralOut)
async def read_referral(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> ReferralOut:
    code = await referral.ensure_code(session, current.user)
    stats = await referral.stats(session, current.user.id)
    link = (
        f"https://t.me/{settings.bot_username}?start={referral.PAYLOAD_PREFIX}{code}"
        if settings.bot_username
        else None
    )
    return ReferralOut(
        code=code, link=link, invited=stats.invited, active=stats.active, earned=stats.earned
    )
