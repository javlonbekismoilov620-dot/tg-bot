"""Admin: viktorina savollari, klublar va marafonlar (audit bilan)."""

from __future__ import annotations

import secrets
from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import AuditAction
from marifa.core.text_search import slugify
from marifa.db.models import Club, Marathon, QuizQuestion, User
from marifa.services import audit, clubs
from marifa.services.admin_catalog import PAGE_SIZE, AdminPage
from marifa.services.exceptions import InvalidInputError

QUIZ_TOPICS = ("authors", "content", "history")


class QuizForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    topic: Literal["authors", "content", "history"]
    question: Annotated[str, StringConstraints(min_length=10, max_length=300)]
    options: list[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = Field(
        min_length=4, max_length=4
    )
    correct_index: int = Field(ge=0, le=3)
    explanation: Annotated[str, StringConstraints(max_length=500)] | None = None

    @field_validator("options")
    @classmethod
    def _distinct(cls, value: list[str]) -> list[str]:
        if len({option.casefold() for option in value}) != 4:
            raise ValueError("options must be distinct")
        return value


async def list_questions(session: AsyncSession, *, page: int = 0) -> AdminPage[QuizQuestion]:
    total = int(await session.scalar(select(func.count(QuizQuestion.id))) or 0)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(page, 0), pages - 1)
    rows = await session.execute(
        select(QuizQuestion)
        .order_by(QuizQuestion.id.desc())
        .offset(page * PAGE_SIZE)
        .limit(PAGE_SIZE)
    )
    return AdminPage(items=list(rows.scalars()), page=page, pages=pages, total=total)


async def create_question(session: AsyncSession, *, actor: User, form: QuizForm) -> QuizQuestion:
    question = QuizQuestion(
        slug=f"admin-{secrets.token_hex(6)}",
        topic=form.topic,
        question=form.question,
        options=form.options,
        correct_index=form.correct_index,
        explanation=form.explanation or None,
    )
    session.add(question)
    await session.flush()
    await audit.record(
        session, AuditAction.QUIZ_SAVED, actor_id=actor.id, target_type="quiz",
        target_id=question.id, meta={"created": True},
    )  # fmt: skip
    return question


async def set_question_active(
    session: AsyncSession, *, actor: User, question_id: int, active: bool
) -> QuizQuestion:
    question = await session.get(QuizQuestion, question_id)
    if question is None:
        raise InvalidInputError("question not found")
    question.is_active = active
    await audit.record(
        session, AuditAction.QUIZ_SAVED, actor_id=actor.id, target_type="quiz",
        target_id=question_id, meta={"is_active": active},
    )  # fmt: skip
    await session.flush()
    return question


class ClubForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Annotated[str, StringConstraints(min_length=3, max_length=128)]
    description: Annotated[str, StringConstraints(max_length=1000)] | None = None
    telegram_url: (
        Annotated[str, StringConstraints(pattern=r"^https://t\.me/\S+$", max_length=255)] | None
    ) = None


class MarathonForm(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Annotated[str, StringConstraints(min_length=3, max_length=128)]
    description: Annotated[str, StringConstraints(max_length=1000)] | None = None
    unit: Literal["pages", "books"]
    target: int = Field(gt=0, le=100_000)
    starts_on: date
    ends_on: date
    reward_coins: int = Field(default=0, ge=0, le=1000)

    @model_validator(mode="after")
    def _dates(self) -> MarathonForm:
        if self.ends_on < self.starts_on:
            raise ValueError("ends_on before starts_on")
        return self


async def _slug(session: AsyncSession, model: type[Club] | type[Marathon], text: str) -> str:
    base = (slugify(text) or "item")[:56]
    slug, n = base, 2
    while await session.scalar(select(func.count()).select_from(model).where(model.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    return slug


async def create_club(session: AsyncSession, *, actor: User, form: ClubForm) -> Club:
    club = await clubs.create_club(
        session,
        slug=await _slug(session, Club, form.name),
        name=form.name,
        description=form.description or None,
        telegram_url=form.telegram_url or None,
    )
    await audit.record(
        session, AuditAction.CLUB_CREATED, actor_id=actor.id, target_type="club",
        target_id=club.id, meta={"name": club.name},
    )  # fmt: skip
    return club


async def create_marathon(session: AsyncSession, *, actor: User, form: MarathonForm) -> Marathon:
    marathon = await clubs.create_marathon(
        session,
        slug=await _slug(session, Marathon, form.title),
        title=form.title,
        unit=form.unit,
        target=form.target,
        starts_on=form.starts_on,
        ends_on=form.ends_on,
        reward_coins=form.reward_coins,
        description=form.description or None,
    )
    await audit.record(
        session, AuditAction.MARATHON_CREATED, actor_id=actor.id, target_type="marathon",
        target_id=marathon.id, meta={"title": marathon.title, "reward": marathon.reward_coins},
    )  # fmt: skip
    return marathon
