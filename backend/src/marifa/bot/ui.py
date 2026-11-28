"""Ekranlarni ko‘rsatish: callback’da xabar tahrirlanadi (chat toza qoladi), aks holda yangisi."""

from __future__ import annotations

from contextlib import suppress
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message

from marifa.bot.views.screens import Screen

#: Telegram’ning 🎉 xabar effekti (faqat shaxsiy chatlarda ishlaydi).
CONFETTI_EFFECT_ID = "5046509860389126442"


def _options(screen: Screen) -> dict[str, Any]:
    """Klaviatura va (bo‘lsa) muqova ko‘rinishi. Ko‘rinish berilmasa — bot standarti (o‘chiq)."""
    options: dict[str, Any] = {"reply_markup": screen.markup}
    if (preview := screen.link_preview) is not None:
        options["link_preview_options"] = preview
    return options


async def render(event: Message | CallbackQuery, screen: Screen) -> Message | None:
    if isinstance(event, CallbackQuery):
        message = event.message
        if isinstance(message, Message):
            try:
                result = await message.edit_text(screen.text, **_options(screen))
            except TelegramBadRequest as exc:
                if "message is not modified" in exc.message:
                    return message
                # Xabarni tahrirlab bo‘lmasa (juda eski yoki boshqa turdagi) — yangisini yuboramiz.
                return await message.answer(screen.text, **_options(screen))
            return result if isinstance(result, Message) else message
        if event.bot is not None:
            return await event.bot.send_message(event.from_user.id, screen.text, **_options(screen))
        return None
    return await event.answer(screen.text, **_options(screen))


async def send(bot: Bot, chat_id: int, screen: Screen, *, effect_id: str | None = None) -> Message:
    try:
        return await bot.send_message(
            chat_id, screen.text, message_effect_id=effect_id, **_options(screen)
        )
    except TelegramBadRequest:
        if effect_id is None:
            raise
        # Effekt qo‘llab-quvvatlanmasa — effektsiz yuboramiz.
        return await bot.send_message(chat_id, screen.text, **_options(screen))


async def strip_keyboard(bot: Bot, chat_id: int, message_id: int | None) -> None:
    """Matn kiritilgandan so‘ng oldingi ekrandagi tugmalarni olib tashlaydi."""
    if message_id is None:
        return
    with suppress(TelegramBadRequest):
        await bot.edit_message_reply_markup(
            chat_id=chat_id, message_id=message_id, reply_markup=None
        )


def with_notice(screen: Screen, notice: str) -> Screen:
    return Screen(f"{notice}\n\n{screen.text}", screen.markup, screen.preview_url)
