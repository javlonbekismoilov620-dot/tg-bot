"""Onboarding: welcome → tanishtiruv → ism → qiziqishlar → janrlar → maqsad → maxfiylik.

Barcha oraliq javoblar FSM’da saqlanadi va faqat oxirgi qadamda bitta atomar
tranzaksiyada bazaga yoziladi (`services.onboarding.complete_onboarding`).
"""

from __future__ import annotations

from contextlib import suppress
from typing import Any

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import Act, OnbCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.common import show_main_menu
from marifa.bot.states import OnboardingSG
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.catalog import MAX_FAVORITE_CATEGORIES
from marifa.core.enums import GoalPeriod, GoalUnit, ReadingInterest
from marifa.core.goals import (
    PRESETS_BY_CODE,
    GoalSpec,
    GoalValidationError,
    allowed_units,
    validate_custom_goal,
)
from marifa.core.validation import normalize_display_name, parse_positive_int
from marifa.db.models import User
from marifa.logging import get_logger
from marifa.services import goals, users
from marifa.services.exceptions import AlreadyOnboardedError, InvalidInputError
from marifa.services.onboarding import OnboardingData, complete_onboarding

router = Router(name="onboarding")
log = get_logger(__name__)

Event = Message | CallbackQuery


def _is(act: Act) -> Any:
    return OnbCb.filter(F.act == act.value)


# ───────────────────────────── Qadamlar ─────────────────────────────


async def go_intro(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.intro)
    await ui.render(event, screens.intro())


async def go_name(event: Event, state: FSMContext, user: User) -> None:
    await state.set_state(OnboardingSG.name)
    message = await ui.render(event, screens.ask_name(normalize_display_name(user.first_name)))
    if message is not None:
        await state.update_data(screen_id=message.message_id)


async def go_interests(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.interests)
    data = await state.get_data()
    await ui.render(event, screens.ask_interests(data.get("interests", [])))


async def go_genres(event: Event, state: FSMContext, session: AsyncSession) -> None:
    await state.set_state(OnboardingSG.genres)
    data = await state.get_data()
    categories = await users.list_active_categories(session)
    await ui.render(event, screens.ask_genres(categories, data.get("genres", [])))


async def go_goal(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.goal)
    await ui.render(event, screens.ask_goal())


async def go_goal_period(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.goal_period)
    await ui.render(event, screens.ask_goal_period(screens.onb_cb))


async def go_goal_unit(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.goal_unit)
    period = (await state.get_data()).get("goal_period")
    await ui.render(
        event, screens.ask_goal_unit(screens.onb_cb, GoalPeriod(period) if period else None)
    )


async def go_goal_target(event: Event, state: FSMContext) -> None:
    data = await state.get_data()
    period, unit = data.get("goal_period"), data.get("goal_unit")
    if period is None or unit is None:
        await go_goal_period(event, state)
        return
    await state.set_state(OnboardingSG.goal_target)
    message = await ui.render(
        event, screens.ask_goal_target(screens.onb_cb, GoalPeriod(period), GoalUnit(unit))
    )
    if message is not None:
        await state.update_data(screen_id=message.message_id)


async def go_privacy(event: Event, state: FSMContext) -> None:
    await state.set_state(OnboardingSG.privacy)
    await ui.render(event, screens.ask_privacy())


async def restart(
    callback: CallbackQuery, state: FSMContext, user: User, answer: CallbackAnswer
) -> None:
    answer.text = texts.SESSION_RESTARTED
    await state.set_data({})
    await go_name(callback, state, user)


# ───────────────────────────── Himoya ─────────────────────────────


@router.callback_query(OnbCb.filter(), OnboardedFilter())
async def already_onboarded(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    callback_answer.text = texts.STALE_BUTTON
    await show_main_menu(callback, user, session, settings)


# ───────────────────────────── Kirish ─────────────────────────────


@router.callback_query(_is(Act.BEGIN))
async def on_begin(callback: CallbackQuery, state: FSMContext) -> None:
    await go_intro(callback, state)


@router.callback_query(_is(Act.INTRO_NEXT))
async def on_intro_next(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await go_name(callback, state, user)


@router.callback_query(_is(Act.RESUME))
async def on_resume(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await go_name(callback, state, user)


# ───────────────────────────── 1. Ism ─────────────────────────────


@router.callback_query(OnboardingSG.name, _is(Act.KEEP_NAME))
async def on_keep_name(
    callback: CallbackQuery, state: FSMContext, user: User, callback_answer: CallbackAnswer
) -> None:
    name = normalize_display_name(user.first_name)
    if name is None:
        callback_answer.text = texts.NAME_INVALID
        callback_answer.show_alert = True
        return
    await state.update_data(display_name=name)
    await go_interests(callback, state)


@router.message(OnboardingSG.name, ~F.text.startswith("/"))
async def on_name_text(message: Message, state: FSMContext, bot: Bot) -> None:
    name = normalize_display_name(message.text or "")
    if name is None:
        await message.answer(texts.NAME_INVALID)
        return
    data = await state.get_data()
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await state.update_data(display_name=name)
    await go_interests(message, state)


# ───────────────────────────── 2. Qiziqishlar ─────────────────────────────


@router.callback_query(OnboardingSG.interests, _is(Act.INTEREST))
async def on_interest_toggle(
    callback: CallbackQuery, callback_data: OnbCb, state: FSMContext
) -> None:
    if callback_data.val not in {item.value for item in ReadingInterest}:
        return
    data = await state.get_data()
    selected: list[str] = list(data.get("interests", []))
    if callback_data.val in selected:
        selected.remove(callback_data.val)
    else:
        selected.append(callback_data.val)
    await state.update_data(interests=selected)
    await ui.render(callback, screens.ask_interests(selected))


@router.callback_query(OnboardingSG.interests, _is(Act.INTERESTS_DONE))
async def on_interests_done(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    data = await state.get_data()
    if not data.get("interests"):
        callback_answer.text = texts.INTERESTS_REQUIRED
        return
    await go_genres(callback, state, session)


# ───────────────────────────── 3. Janrlar ─────────────────────────────


@router.callback_query(OnboardingSG.genres, _is(Act.GENRE))
async def on_genre_toggle(
    callback: CallbackQuery,
    callback_data: OnbCb,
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
    data = await state.get_data()
    selected: list[int] = list(data.get("genres", []))
    if category_id in selected:
        selected.remove(category_id)
    elif len(selected) >= MAX_FAVORITE_CATEGORIES:
        callback_answer.text = texts.GENRES_LIMIT.format(max=MAX_FAVORITE_CATEGORIES)
        return
    else:
        selected.append(category_id)
    await state.update_data(genres=selected)
    await ui.render(callback, screens.ask_genres(categories, selected))


@router.callback_query(OnboardingSG.genres, _is(Act.GENRES_DONE))
async def on_genres_done(
    callback: CallbackQuery, state: FSMContext, callback_answer: CallbackAnswer
) -> None:
    data = await state.get_data()
    if not data.get("genres"):
        callback_answer.text = texts.GENRES_REQUIRED
        return
    await go_goal(callback, state)


# ───────────────────────────── 4. Maqsad ─────────────────────────────


@router.callback_query(OnboardingSG.goal, _is(Act.GOAL_PRESET))
async def on_goal_preset(callback: CallbackQuery, callback_data: OnbCb, state: FSMContext) -> None:
    preset = PRESETS_BY_CODE.get(callback_data.val)
    if preset is None:
        return
    await state.update_data(goal=_spec_to_data(preset.spec))
    await go_privacy(callback, state)


@router.callback_query(OnboardingSG.goal, _is(Act.GOAL_SKIP))
async def on_goal_skip(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(goal=None)
    await go_privacy(callback, state)


@router.callback_query(OnboardingSG.goal, _is(Act.GOAL_CUSTOM))
async def on_goal_custom(callback: CallbackQuery, state: FSMContext) -> None:
    await go_goal_period(callback, state)


@router.callback_query(OnboardingSG.goal_period, _is(Act.PERIOD))
async def on_goal_period(callback: CallbackQuery, callback_data: OnbCb, state: FSMContext) -> None:
    if callback_data.val not in {item.value for item in GoalPeriod}:
        return
    await state.update_data(goal_period=callback_data.val)
    await go_goal_unit(callback, state)


@router.callback_query(OnboardingSG.goal_unit, _is(Act.UNIT))
async def on_goal_unit(callback: CallbackQuery, callback_data: OnbCb, state: FSMContext) -> None:
    period = (await state.get_data()).get("goal_period")
    if period is None or callback_data.val not in allowed_units(GoalPeriod(period)):
        return
    await state.update_data(goal_unit=callback_data.val)
    await go_goal_target(callback, state)


@router.message(OnboardingSG.goal_target, ~F.text.startswith("/"))
async def on_goal_target_text(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    if data.get("goal_period") is None or data.get("goal_unit") is None:
        await go_goal_period(message, state)
        return
    period, unit = GoalPeriod(data["goal_period"]), GoalUnit(data["goal_unit"])
    try:
        spec = validate_custom_goal(period, unit, parse_positive_int(message.text or "") or 0)
    except GoalValidationError as exc:
        await message.answer(texts.GOAL_TARGET_INVALID.format(low=exc.low, high=exc.high))
        return
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await state.update_data(goal=_spec_to_data(spec))
    await go_privacy(message, state)


# ───────────────────────────── 5. Maxfiylik va yakun ─────────────────────────────


@router.callback_query(OnboardingSG.privacy, _is(Act.PRIVACY))
async def on_privacy(
    callback: CallbackQuery,
    callback_data: OnbCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    bot: Bot,
    callback_answer: CallbackAnswer,
) -> None:
    if callback_data.val not in {"public", "private"}:
        return
    data = await state.get_data()
    try:
        payload = OnboardingData(
            display_name=data["display_name"],
            interests=list(data["interests"]),
            category_ids=[int(value) for value in data["genres"]],
            goal=_spec_from_data(data.get("goal")),
            profile_public=callback_data.val == "public",
        )
    except (KeyError, TypeError, ValueError):
        await restart(callback, state, user, callback_answer)
        return

    try:
        result = await complete_onboarding(
            session, user.id, payload, secret_key=settings.secret_key.get_secret_value()
        )
    except AlreadyOnboardedError:
        await state.clear()
        await show_main_menu(callback, user, session, settings)
        return
    except InvalidInputError:
        await session.rollback()
        await restart(callback, state, user, callback_answer)
        return

    await session.commit()
    await state.clear()
    log.info("onboarding_completed", bonus=result.bonus_awarded, goal=payload.goal is not None)

    fresh = await users.load_with_favorites(session, user.id)
    goal = await goals.get_active_goal(session, user.id)
    done = screens.onboarding_done(fresh, goal, fresh.favorite_categories, result.bonus_awarded)

    await _close_screen(callback)
    await ui.send(bot, callback.from_user.id, done, effect_id=ui.CONFETTI_EFFECT_ID)


async def _close_screen(callback: CallbackQuery) -> None:
    """Oxirgi so‘rovnoma ekranini olib tashlaydi, chat toza qoladi."""
    message = callback.message
    if not isinstance(message, Message):
        return
    try:
        await message.delete()
    except TelegramBadRequest:
        with suppress(TelegramBadRequest):
            await message.edit_text(texts.ONBOARDING_FINISHED_SCREEN, reply_markup=None)


# ───────────────────────────── Orqaga va eskirgan tugmalar ─────────────────────────────


@router.callback_query(StateFilter(OnboardingSG), _is(Act.BACK))
async def on_back(
    callback: CallbackQuery,
    callback_data: OnbCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    target = callback_data.val
    if target == "intro":
        await go_intro(callback, state)
    elif target == "name":
        await go_name(callback, state, user)
    elif target == "interests":
        await go_interests(callback, state)
    elif target == "genres":
        await go_genres(callback, state, session)
    elif target == "goal":
        await go_goal(callback, state)
    elif target == "goal_period":
        await go_goal_period(callback, state)
    elif target == "goal_unit":
        await go_goal_unit(callback, state)
    else:
        await go_name(callback, state, user)


@router.callback_query(OnbCb.filter())
async def on_stale(
    callback: CallbackQuery, state: FSMContext, user: User, callback_answer: CallbackAnswer
) -> None:
    """Holatga mos kelmagan onboarding tugmasi (masalan, bot qayta ishga tushganda)."""
    await restart(callback, state, user, callback_answer)


# ───────────────────────────── Yordamchilar ─────────────────────────────


def _spec_to_data(spec: GoalSpec) -> dict[str, Any]:
    return {
        "period": spec.period.value,
        "unit": spec.unit.value,
        "target": spec.target,
        "preset": spec.preset_code,
    }


def _spec_from_data(raw: dict[str, Any] | None) -> GoalSpec | None:
    if raw is None:
        return None
    preset = raw.get("preset")
    if preset:
        return PRESETS_BY_CODE[preset].spec
    return validate_custom_goal(
        GoalPeriod(raw["period"]), GoalUnit(raw["unit"]), int(raw["target"])
    )
