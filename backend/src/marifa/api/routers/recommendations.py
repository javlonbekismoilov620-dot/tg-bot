"""Kitob tavsiyalari API: so‘rovnoma javoblari → AI (yoki qoidaviy) tavsiyalar, kun kitobi."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from marifa.api.deps import CurrentUserDep, SessionDep, SettingsDep
from marifa.api.routers.catalog import _summary
from marifa.api.schemas import BookSummaryOut
from marifa.core.timeutils import local_today, utcnow
from marifa.services import recommender
from marifa.services.recommender import Answers, Length, Mood, Recommender, Result, Topic, Want

router = APIRouter(prefix="/api/v1", tags=["recommendations"])


def get_ai_recommender(request: Request) -> Recommender | None:
    return getattr(request.app.state, "ai_recommender", None)


AiDep = Annotated[Recommender | None, Depends(get_ai_recommender)]


class RecommendIn(BaseModel):
    want: Want = Want.ANY
    category_id: Annotated[int | None, Field(gt=0)] = None
    topic: Topic = Topic.ANY
    topic_text: Annotated[str | None, Field(min_length=2, max_length=60)] = None
    length: Length = Length.ANY
    mood: Mood = Mood.ANY
    #: “Boshqa variantlar”: yaqinda xuddi shu javoblar bilan tavsiya qilinganlar chiqarib tashlanadi.
    exclude_recent: bool = False

    def to_answers(self) -> Answers:
        text = " ".join(self.topic_text.split()) if self.topic_text else None
        return Answers(
            want=self.want,
            category_id=self.category_id,
            topic=self.topic,
            topic_text=text or None,
            length=self.length,
            mood=self.mood,
        )


class RecommendedBookOut(BaseModel):
    position: int
    reason: str
    book: BookSummaryOut


class RecommendationOut(BaseModel):
    id: int
    source: Literal["ai", "rules"]
    fallback_reason: str | None
    created_at: datetime
    items: list[RecommendedBookOut]


def _out(result: Result) -> RecommendationOut:
    return RecommendationOut(
        id=result.request.id,
        source="ai" if result.by_ai else "rules",
        fallback_reason=result.request.fallback_reason,
        created_at=result.request.created_at,
        items=[
            RecommendedBookOut(position=n, reason=item.reason, book=_summary(item.book))
            for n, item in enumerate(result.items, start=1)
        ],
    )


@router.post("/recommendations", response_model=RecommendationOut, status_code=201)
async def create_recommendation(
    body: RecommendIn,
    current: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
    ai: AiDep,
) -> RecommendationOut:
    answers = body.to_answers()
    exclude: list[int] = []
    if body.exclude_recent:
        since = utcnow() - recommender.REPEAT_WINDOW
        exclude = await recommender.recently_recommended(session, current.user.id, answers, since)
    result = await recommender.recommend(
        session,
        current.user,
        answers,
        settings=settings,
        today=local_today(settings.tz),
        provider=ai,
        exclude=exclude,
    )
    return _out(result)


@router.get("/recommendations/daily", response_model=BookSummaryOut | None)
async def daily_book(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> BookSummaryOut | None:
    book = await recommender.daily_pick(session, current.user, local_today(settings.tz))
    if book is None:
        return None
    return _summary(book)


@router.get("/recommendations/{request_id}", response_model=RecommendationOut)
async def get_recommendation(
    request_id: int, current: CurrentUserDep, session: SessionDep
) -> RecommendationOut:
    result = await recommender.load(session, request_id, current.user.id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return _out(result)
