from __future__ import annotations

from collections.abc import Callable

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from marifa.bot import texts
from marifa.bot.callbacks import Act, NavCb, Section

#: Onboarding va sozlamalarda bir xil klaviaturalarni qayta ishlatish uchun callback fabrikasi.
MakeCb = Callable[[Act, str], CallbackData]


def home_button() -> InlineKeyboardButton:
    return InlineKeyboardButton(text=texts.BTN_HOME, callback_data=NavCb(to=Section.HOME).pack())


def button(text: str, cb: CallbackData) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=cb.pack())


def nav_row(back: CallbackData | None = None, *, home: bool = True) -> list[InlineKeyboardButton]:
    row: list[InlineKeyboardButton] = []
    if back is not None:
        row.append(button(texts.BTN_BACK, back))
    if home:
        row.append(home_button())
    return row


def single(text: str, cb: CallbackData) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[button(text, cb)]])


def home_only() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[home_button()]])


def builder() -> InlineKeyboardBuilder:
    return InlineKeyboardBuilder()
