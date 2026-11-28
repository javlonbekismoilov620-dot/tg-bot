"""Global xatoliklar handleri: xato loglanadi, foydalanuvchiga xushmuomala xabar ko‘rsatiladi."""

from __future__ import annotations

from contextlib import suppress

from aiogram import Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import ErrorEvent

from marifa.bot import texts
from marifa.logging import get_logger

router = Router(name="errors")
log = get_logger(__name__)


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    update = event.update
    log.error(
        "update_failed",
        update_id=update.update_id,
        update_type=update.event_type,
        exc_info=event.exception,
    )
    with suppress(TelegramAPIError):
        if update.callback_query is not None:
            await update.callback_query.answer(texts.ERROR_GENERIC, show_alert=True)
        elif update.message is not None:
            await update.message.answer(texts.ERROR_GENERIC)
    return True
