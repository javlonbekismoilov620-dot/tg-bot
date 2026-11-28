from __future__ import annotations

from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramAPIError
from aiogram.types import TelegramObject, Update
from aiogram.types import User as TgUser

from marifa.bot import texts
from marifa.infra.ratelimit import RateLimiter
from marifa.logging import get_logger

log = get_logger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    """Spam va flooddan himoya: limitdan oshgan yangilanishlar qayta ishlanmaydi."""

    def __init__(self, limiter: RateLimiter) -> None:
        self.limiter = limiter

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        count = await self.limiter.hit(f"tg:{tg_user.id}")
        if count <= self.limiter.limit:
            return await handler(event, data)

        if count == self.limiter.limit + 1:
            log.warning("rate_limited", telegram_id=tg_user.id)
            await self._notify(event)
        elif isinstance(event, Update) and event.callback_query is not None:
            with suppress(TelegramAPIError):
                await event.callback_query.answer()
        return None

    @staticmethod
    async def _notify(event: TelegramObject) -> None:
        if not isinstance(event, Update):
            return
        with suppress(TelegramAPIError):
            if event.callback_query is not None:
                await event.callback_query.answer(texts.THROTTLED, show_alert=True)
            elif event.message is not None:
                await event.message.answer(texts.THROTTLED)
