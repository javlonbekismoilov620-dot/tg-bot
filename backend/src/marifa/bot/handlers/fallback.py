"""Hech bir handler mos kelmaganda — foydalanuvchi hech qachon javobsiz qolmaydi."""

from __future__ import annotations

from aiogram import Router
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer

from marifa.bot import texts, ui
from marifa.bot.views import screens
from marifa.db.models import User

router = Router(name="fallback")


@router.callback_query()
async def unknown_callback(
    callback: CallbackQuery, user: User, callback_answer: CallbackAnswer
) -> None:
    if not user.is_onboarded:
        await ui.render(callback, screens.not_onboarded())
        return
    callback_answer.text = texts.STALE_BUTTON


@router.message()
async def unknown_message(message: Message, user: User) -> None:
    if not user.is_onboarded:
        await ui.render(message, screens.not_onboarded())
        return
    await ui.render(message, screens.fallback())
