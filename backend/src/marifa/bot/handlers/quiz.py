"""🧩 Viktorinalar: holat bazada saqlanadi — bot qayta ishga tushsa ham davom etadi."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import QuizCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.shelf import reward_notices
from marifa.bot.views import community as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import quiz
from marifa.services.exceptions import InvalidInputError
from marifa.services.quiz import QuizKind

router = Router(name="quiz")
router.callback_query.filter(OnboardedFilter())


def _kind(value: str) -> QuizKind:
    try:
        return QuizKind(value)
    except ValueError:
        return QuizKind.DAILY


@router.callback_query(QuizCb.filter(F.a == "home"))
async def on_home(
    callback: CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    today = local_today(settings.tz)
    done = {
        kind: await quiz.get_attempt(session, user.id, quiz.quiz_key(kind, today))
        for kind in QuizKind
    }
    await ui.render(callback, views.quiz_home(await quiz.user_stats(session, user.id), done))


async def _show_current(
    callback: CallbackQuery, session: AsyncSession, user: User, kind: QuizKind, settings: Settings
) -> None:
    attempt = await quiz.start(session, user.id, kind, local_today(settings.tz))
    question = await quiz.current_question(session, attempt)
    if question is None:
        await ui.render(callback, views.quiz_result(attempt))
        return
    await ui.render(callback, views.quiz_question(kind, attempt, question))


@router.callback_query(QuizCb.filter(F.a.in_({"start", "next"})))
async def on_start(
    callback: CallbackQuery,
    callback_data: QuizCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await _show_current(callback, session, user, _kind(callback_data.k), settings)
    except InvalidInputError:
        callback_answer.text = texts.QUIZ_EMPTY


@router.callback_query(QuizCb.filter(F.a == "ans"))
async def on_answer(
    callback: CallbackQuery,
    callback_data: QuizCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    kind = _kind(callback_data.k)
    today = local_today(settings.tz)
    attempt = await quiz.start(session, user.id, kind, today)
    try:
        result = await quiz.answer(
            session, attempt, index=callback_data.i, option=callback_data.v, today=today
        )
    except InvalidInputError:
        # Eski tugma (savolga allaqachon javob berilgan) — joriy holatni ko‘rsatamiz.
        callback_answer.text = texts.STALE_BUTTON
        await _show_current(callback, session, user, kind, settings)
        return
    screen = views.quiz_feedback(kind, attempt, result.question, result.correct, result.finished)
    if result.finished and (notice := await reward_notices(session, user, result.events, settings)):
        screen = ui.with_notice(screen, notice)
    await ui.render(callback, screen)
