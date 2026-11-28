"""🎯 Marralarim va 📅 kunlik vazifalar."""

from __future__ import annotations

from typing import Any

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import Act, GoalCb, NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.shelf import reward_notices
from marifa.bot.states import GoalSG
from marifa.bot.views import gamification as views
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.enums import GoalPeriod, GoalUnit
from marifa.core.goals import (
    PRESETS_BY_CODE,
    GoalSpec,
    GoalValidationError,
    allowed_units,
    validate_custom_goal,
)
from marifa.core.timeutils import local_today
from marifa.core.validation import parse_positive_int
from marifa.db.models import GoalCompletion, User
from marifa.services import daily_tasks, goals, reading_stats
from marifa.services.events import GoalsChecked
from marifa.services.exceptions import InvalidInputError

router = Router(name="goals")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


def _is(act: Act | str) -> Any:
    return GoalCb.filter(F.act == (act.value if isinstance(act, Act) else act))


async def show_goals(
    event: CallbackQuery | Message,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    notice: str | None = None,
) -> None:
    today = local_today(settings.tz)
    progress = [
        await reading_stats.goal_progress(session, goal, today, settings.tz)
        for goal in await goals.list_active(session, user.id)
    ]
    completed = await session.scalar(
        select(func.count(GoalCompletion.id)).where(GoalCompletion.user_id == user.id)
    )
    # “O‘z maqsadini tekshirish” kunlik vazifasi
    extra = await reward_notices(session, user, [GoalsChecked(user.id, today)], settings)
    notice = "\n".join(part for part in (notice, extra) if part) or None
    screen = views.goals_screen(progress, int(completed or 0))
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


@router.callback_query(NavCb.filter(F.to == Section.GOALS))
async def on_goals(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    await show_goals(callback, user=user, session=session, settings=settings)


# ───────────────────────────── Qo‘shish ─────────────────────────────


@router.callback_query(_is("add"))
async def on_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await ui.render(callback, views.goal_add_screen())


async def _save(
    event: CallbackQuery | Message,
    spec: GoalSpec,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    state: FSMContext,
    answer: CallbackAnswer | None,
) -> None:
    await state.clear()
    try:
        await goals.set_main_goal(session, user.id, spec)
    except InvalidInputError:
        if answer is not None:
            answer.text = texts.GOALS_LIMIT
            answer.show_alert = True
        else:
            await event.answer(texts.GOALS_LIMIT)  # type: ignore[union-attr]
        return
    await show_goals(event, user=user, session=session, settings=settings, notice=texts.GOAL_ADDED)


@router.callback_query(_is(Act.GOAL_PRESET))
async def on_preset(
    callback: CallbackQuery,
    callback_data: GoalCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    preset = PRESETS_BY_CODE.get(callback_data.val)
    if preset is None:
        return
    await _save(
        callback, preset.spec, user=user, session=session, settings=settings, state=state,
        answer=callback_answer,
    )  # fmt: skip


@router.callback_query(_is(Act.GOAL_CUSTOM))
async def on_custom(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(GoalSG.period)
    await ui.render(callback, screens.ask_goal_period(views.goal_cb))


@router.callback_query(GoalSG.period, _is(Act.PERIOD))
async def on_period(callback: CallbackQuery, callback_data: GoalCb, state: FSMContext) -> None:
    if callback_data.val not in {p.value for p in GoalPeriod}:
        return
    await state.update_data(goal_period=callback_data.val)
    await state.set_state(GoalSG.unit)
    await ui.render(callback, screens.ask_goal_unit(views.goal_cb, GoalPeriod(callback_data.val)))


@router.callback_query(GoalSG.unit, _is(Act.UNIT))
async def on_unit(callback: CallbackQuery, callback_data: GoalCb, state: FSMContext) -> None:
    period = (await state.get_data()).get("goal_period")
    if period is None or callback_data.val not in allowed_units(GoalPeriod(period)):
        return
    await state.update_data(goal_unit=callback_data.val)
    await state.set_state(GoalSG.target)
    message = await ui.render(
        callback,
        screens.ask_goal_target(views.goal_cb, GoalPeriod(period), GoalUnit(callback_data.val)),
    )
    await state.update_data(screen_id=message.message_id if message else None)


@router.message(GoalSG.target, F.text, ~F.text.startswith("/"))
async def on_target(
    message: Message,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    bot: Bot,
) -> None:
    data = await state.get_data()
    try:
        spec = validate_custom_goal(
            GoalPeriod(data["goal_period"]),
            GoalUnit(data["goal_unit"]),
            parse_positive_int(message.text or "") or 0,
        )
    except GoalValidationError as exc:
        await message.answer(texts.GOAL_TARGET_INVALID.format(low=exc.low, high=exc.high))
        return
    except KeyError:
        await state.clear()
        return
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await _save(
        message, spec, user=user, session=session, settings=settings, state=state, answer=None
    )


@router.callback_query(_is(Act.BACK))
async def on_back(callback: CallbackQuery, callback_data: GoalCb, state: FSMContext) -> None:
    data = await state.get_data()
    if callback_data.val == "goal_period":
        await state.set_state(GoalSG.period)
        await ui.render(callback, screens.ask_goal_period(views.goal_cb))
    elif callback_data.val == "goal_unit" and data.get("goal_period"):
        await state.set_state(GoalSG.unit)
        await ui.render(
            callback, screens.ask_goal_unit(views.goal_cb, GoalPeriod(data["goal_period"]))
        )
    else:
        await state.clear()
        await ui.render(callback, views.goal_add_screen())


# ───────────────────────────── O‘chirish ─────────────────────────────


@router.callback_query(_is("del"))
async def on_delete(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    await ui.render(callback, views.goal_delete_screen(await goals.list_active(session, user.id)))


@router.callback_query(_is("del_ok"))
async def on_delete_confirm(
    callback: CallbackQuery,
    callback_data: GoalCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    if callback_data.val.isdigit():
        await goals.archive_goal(session, user.id, int(callback_data.val))
    callback_answer.text = texts.GOAL_DELETED
    await show_goals(callback, user=user, session=session, settings=settings)


# ───────────────────────────── Kunlik vazifalar ─────────────────────────────


@router.callback_query(_is("tasks"))
async def on_tasks(
    callback: CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    states = await daily_tasks.today(session, user.id, local_today(settings.tz))
    await ui.render(callback, views.tasks_screen(states))


@router.callback_query(GoalCb.filter())
async def on_stale(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    callback_answer.text = texts.STALE_BUTTON
    await show_goals(callback, user=user, session=session, settings=settings)
