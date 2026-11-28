"""Qayta ishlatiladigan tanlov klaviaturalari: qiziqishlar, janrlar, maqsadlar."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup

from marifa.bot import texts
from marifa.bot.callbacks import Act
from marifa.bot.keyboards.common import MakeCb, builder, button, nav_row
from marifa.bot.views.format import goal_text
from marifa.core.enums import GoalPeriod, GoalUnit, ReadingInterest
from marifa.core.goals import GOAL_PRESETS, allowed_units
from marifa.db.models import Category


def interests_keyboard(
    selected: Collection[str],
    make_cb: MakeCb,
    *,
    done_label: str,
    back: CallbackData | None,
    home: bool = False,
) -> InlineKeyboardMarkup:
    kb = builder()
    for interest in ReadingInterest:
        emoji, title = texts.INTEREST_LABELS[interest]
        label = (
            f"{texts.SELECTED_MARK} {title}" if interest.value in selected else f"{emoji} {title}"
        )
        kb.row(button(label, make_cb(Act.INTEREST, interest.value)))
    kb.row(button(done_label, make_cb(Act.INTERESTS_DONE, "")))
    if row := nav_row(back, home=home):
        kb.row(*row)
    return kb.as_markup()


def genres_keyboard(
    categories: Sequence[Category],
    selected_ids: Collection[int],
    make_cb: MakeCb,
    *,
    done_label: str,
    back: CallbackData | None,
    home: bool = False,
) -> InlineKeyboardMarkup:
    kb = builder()
    for category in categories:
        label = (
            f"{texts.SELECTED_MARK} {category.name}"
            if category.id in selected_ids
            else category.label
        )
        kb.add(button(label, make_cb(Act.GENRE, str(category.id))))
    kb.adjust(2)
    kb.row(button(done_label, make_cb(Act.GENRES_DONE, "")))
    if row := nav_row(back, home=home):
        kb.row(*row)
    return kb.as_markup()


def goal_keyboard(
    make_cb: MakeCb,
    *,
    back: CallbackData | None,
    allow_skip: bool,
    allow_remove: bool,
    home: bool = False,
) -> InlineKeyboardMarkup:
    kb = builder()
    for preset in GOAL_PRESETS:
        spec = preset.spec
        kb.row(
            button(
                goal_text(spec.period, spec.unit, spec.target),
                make_cb(Act.GOAL_PRESET, preset.code),
            )
        )
    kb.row(button(texts.BTN_GOAL_CUSTOM, make_cb(Act.GOAL_CUSTOM, "")))
    if allow_skip:
        kb.row(button(texts.BTN_GOAL_SKIP, make_cb(Act.GOAL_SKIP, "")))
    if allow_remove:
        kb.row(button(texts.BTN_GOAL_REMOVE, make_cb(Act.GOAL_REMOVE, "")))
    if row := nav_row(back, home=home):
        kb.row(*row)
    return kb.as_markup()


def period_keyboard(make_cb: MakeCb, *, back: CallbackData) -> InlineKeyboardMarkup:
    kb = builder()
    for period in GoalPeriod:
        kb.add(button(texts.PERIOD_BUTTONS[period], make_cb(Act.PERIOD, period.value)))
    kb.adjust(2)
    kb.row(*nav_row(back, home=False))
    return kb.as_markup()


def unit_keyboard(
    make_cb: MakeCb, *, back: CallbackData, period: GoalPeriod | None = None
) -> InlineKeyboardMarkup:
    kb = builder()
    for unit in allowed_units(period) if period is not None else tuple(GoalUnit):
        kb.add(button(texts.UNIT_BUTTONS[unit], make_cb(Act.UNIT, unit.value)))
    kb.adjust(2)
    kb.row(*nav_row(back, home=False))
    return kb.as_markup()


def back_keyboard(back: CallbackData) -> InlineKeyboardMarkup:
    kb = builder()
    kb.row(*nav_row(back, home=False))
    return kb.as_markup()
