"""Sozlamalar: ism, qiziqishlar, janrlar, maqsad, maxfiylik va hisobni o‘chirish."""

from __future__ import annotations

from typing import Any

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import Act, NavCb, Section, SetCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.states import SettingsSG
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.catalog import MAX_FAVORITE_CATEGORIES, MIN_FAVORITE_CATEGORIES
from marifa.core.enums import GoalPeriod, GoalUnit, ReadingInterest
from marifa.core.goals import (
    PRESETS_BY_CODE,
    GoalValidationError,
    allowed_units,
    validate_custom_goal,
)
from marifa.core.validation import parse_positive_int
from marifa.db.models import User
from marifa.logging import get_logger
from marifa.services import goals, users
from marifa.services.exceptions import InvalidInputError

router = Router(name="settings")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())
log = get_logger(__name__)

Event = Message | CallbackQuery


def _is(act: Act) -> Any:
    return SetCb.filter(F.act == act.value)


async def show_settings(
    event: Event, user: User, session: AsyncSession, *, notice: str | None = None
) -> None:
    goal = await goals.get_active_goal(session, user.id)
    genres = await users.favorite_category_ids(session, user.id)
    screen = screens.settings(user, goal, len(genres))
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


# ───────────────────────────── Kirish ─────────────────────────────


@router.message(Command("settings"))
async def cmd_settings(
    message: Message, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await show_settings(message, user, session)


@router.callback_query(NavCb.filter(F.to == Section.SETTINGS))
async def on_settings(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await show_settings(callback, user, session)


@router.callback_query(_is(Act.CANCEL))
async def on_cancel(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await show_settings(callback, user, session)


# ───────────────────────────── Ism ─────────────────────────────


@router.callback_query(_is(Act.NAME))
async def on_name(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await state.set_state(SettingsSG.name)
    message = await ui.render(callback, screens.settings_ask_name(user.name))
    if message is not None:
        await state.update_data(screen_id=message.message_id)


@router.message(SettingsSG.name, ~F.text.startswith("/"))
async def on_name_text(
    message: Message, state: FSMContext, user: User, session: AsyncSession, bot: Bot
) -> None:
    try:
        await users.set_display_name(session, user, message.text or "")
    except InvalidInputError:
        await message.answer(texts.NAME_INVALID)
        return
    data = await state.get_data()
    await state.clear()
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await show_settings(message, user, session, notice=texts.SAVED)


# ───────────────────────────── Qiziqishlar ─────────────────────────────


@router.callback_query(_is(Act.INTERESTS))
async def on_interests(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await state.set_state(SettingsSG.interests)
    await state.update_data(interests=list(user.interests))
    await ui.render(callback, screens.settings_interests(user.interests))


@router.callback_query(SettingsSG.interests, _is(Act.INTEREST))
async def on_interest_toggle(
    callback: CallbackQuery, callback_data: SetCb, state: FSMContext
) -> None:
    if callback_data.val not in {item.value for item in ReadingInterest}:
        return
    selected: list[str] = list((await state.get_data()).get("interests", []))
    if callback_data.val in selected:
        selected.remove(callback_data.val)
    else:
        selected.append(callback_data.val)
    await state.update_data(interests=selected)
    await ui.render(callback, screens.settings_interests(selected))


@router.callback_query(SettingsSG.interests, _is(Act.INTERESTS_DONE))
async def on_interests_save(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    selected = (await state.get_data()).get("interests", [])
    try:
        await users.set_interests(session, user, selected)
    except InvalidInputError:
        callback_answer.text = texts.INTERESTS_REQUIRED
        return
    await state.clear()
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


# ───────────────────────────── Janrlar ─────────────────────────────


@router.callback_query(_is(Act.GENRES))
async def on_genres(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    selected = await users.favorite_category_ids(session, user.id)
    categories = await users.list_active_categories(session)
    await state.set_state(SettingsSG.genres)
    await state.update_data(genres=selected)
    await ui.render(callback, screens.settings_genres(categories, selected))


@router.callback_query(SettingsSG.genres, _is(Act.GENRE))
async def on_genre_toggle(
    callback: CallbackQuery,
    callback_data: SetCb,
    state: FSMContext,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    categories = await users.list_active_categories(session)
    try:
        category_id = int(callback_data.val)
    except ValueError:
        return
    if category_id not in {category.id for category in categories}:
        return
    selected: list[int] = list((await state.get_data()).get("genres", []))
    if category_id in selected:
        selected.remove(category_id)
    elif len(selected) >= MAX_FAVORITE_CATEGORIES:
        callback_answer.text = texts.GENRES_LIMIT.format(max=MAX_FAVORITE_CATEGORIES)
        return
    else:
        selected.append(category_id)
    await state.update_data(genres=selected)
    await ui.render(callback, screens.settings_genres(categories, selected))


@router.callback_query(SettingsSG.genres, _is(Act.GENRES_DONE))
async def on_genres_save(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    selected = (await state.get_data()).get("genres", [])
    if len(selected) < MIN_FAVORITE_CATEGORIES:
        callback_answer.text = texts.GENRES_REQUIRED
        return
    try:
        await users.set_favorite_categories(session, user, selected)
    except InvalidInputError:
        callback_answer.text = texts.GENRES_REQUIRED
        return
    await state.clear()
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


# ───────────────────────────── Maqsad ─────────────────────────────


@router.callback_query(_is(Act.GOAL))
async def on_goal(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.set_state(SettingsSG.goal)
    await ui.render(callback, screens.settings_goal(await goals.get_active_goal(session, user.id)))


@router.callback_query(SettingsSG.goal, _is(Act.GOAL_PRESET))
async def on_goal_preset(
    callback: CallbackQuery,
    callback_data: SetCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    preset = PRESETS_BY_CODE.get(callback_data.val)
    if preset is None:
        return
    await goals.set_main_goal(session, user.id, preset.spec)
    await state.clear()
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


@router.callback_query(SettingsSG.goal, _is(Act.GOAL_REMOVE))
async def on_goal_remove(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    await goals.clear_goal(session, user.id)
    await state.clear()
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


@router.callback_query(SettingsSG.goal, _is(Act.GOAL_CUSTOM))
async def on_goal_custom(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SettingsSG.goal_period)
    await ui.render(callback, screens.ask_goal_period(screens.set_cb))


@router.callback_query(SettingsSG.goal_period, _is(Act.PERIOD))
async def on_goal_period(callback: CallbackQuery, callback_data: SetCb, state: FSMContext) -> None:
    if callback_data.val not in {item.value for item in GoalPeriod}:
        return
    await state.update_data(goal_period=callback_data.val)
    await state.set_state(SettingsSG.goal_unit)
    await ui.render(callback, screens.ask_goal_unit(screens.set_cb, GoalPeriod(callback_data.val)))


@router.callback_query(SettingsSG.goal_unit, _is(Act.UNIT))
async def on_goal_unit(callback: CallbackQuery, callback_data: SetCb, state: FSMContext) -> None:
    data = await state.get_data()
    period = data.get("goal_period")
    if period is not None and callback_data.val not in allowed_units(GoalPeriod(period)):
        return
    if data.get("goal_period") is None:
        await state.set_state(SettingsSG.goal_period)
        await ui.render(callback, screens.ask_goal_period(screens.set_cb))
        return
    await state.update_data(goal_unit=callback_data.val)
    await state.set_state(SettingsSG.goal_target)
    message = await ui.render(
        callback,
        screens.ask_goal_target(
            screens.set_cb, GoalPeriod(data["goal_period"]), GoalUnit(callback_data.val)
        ),
    )
    if message is not None:
        await state.update_data(screen_id=message.message_id)


@router.message(SettingsSG.goal_target, ~F.text.startswith("/"))
async def on_goal_target_text(
    message: Message, state: FSMContext, user: User, session: AsyncSession, bot: Bot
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
        await show_settings(message, user, session)
        return
    await goals.set_main_goal(session, user.id, spec)
    await state.clear()
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await show_settings(message, user, session, notice=texts.SAVED)


@router.callback_query(SettingsSG.goal_period, _is(Act.BACK))
@router.callback_query(SettingsSG.goal_unit, _is(Act.BACK))
@router.callback_query(SettingsSG.goal_target, _is(Act.BACK))
async def on_goal_back(
    callback: CallbackQuery,
    callback_data: SetCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    if callback_data.val == "goal_period":
        await state.set_state(SettingsSG.goal_period)
        await ui.render(callback, screens.ask_goal_period(screens.set_cb))
    elif callback_data.val == "goal_unit":
        await state.set_state(SettingsSG.goal_unit)
        period = (await state.get_data()).get("goal_period")
        await ui.render(
            callback, screens.ask_goal_unit(screens.set_cb, GoalPeriod(period) if period else None)
        )
    else:
        await state.set_state(SettingsSG.goal)
        await ui.render(
            callback, screens.settings_goal(await goals.get_active_goal(session, user.id))
        )


# ───────────────────────────── Maxfiylik ─────────────────────────────


@router.callback_query(_is(Act.TOGGLE_PUBLIC))
async def on_toggle_public(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    await users.set_privacy(session, user, profile_public=not user.is_profile_public)
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


@router.callback_query(_is(Act.TOGGLE_LEADERBOARD))
async def on_toggle_leaderboard(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    try:
        await users.set_privacy(session, user, show_in_leaderboard=not user.show_in_leaderboard)
    except InvalidInputError:
        callback_answer.text = texts.LEADERBOARD_NEEDS_PUBLIC
        callback_answer.show_alert = True
        return
    callback_answer.text = texts.SAVED
    await show_settings(callback, user, session)


# ───────────────────────────── Hisobni o‘chirish ─────────────────────────────


@router.callback_query(_is(Act.DELETE))
async def on_delete(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await ui.render(callback, screens.delete_confirm())


@router.callback_query(_is(Act.DELETE_CONFIRM))
async def on_delete_confirm(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await users.delete_account(session, user, secret_key=settings.secret_key.get_secret_value())
    await session.commit()
    await state.clear()
    log.info("account_deleted")
    await ui.render(callback, screens.Screen(texts.DELETED))


# ───────────────────────────── Eskirgan tugmalar ─────────────────────────────


@router.callback_query(SetCb.filter())
async def on_stale(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    callback_answer.text = texts.STALE_BUTTON
    await show_settings(callback, user, session)
