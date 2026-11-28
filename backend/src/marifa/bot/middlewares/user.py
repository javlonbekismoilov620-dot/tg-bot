from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

import structlog
from aiogram import BaseMiddleware
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Chat, TelegramObject, Update
from aiogram.types import User as TgUser
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts
from marifa.config import Settings
from marifa.services.users import TelegramProfile, sync_telegram_user

_TAGS_RE = re.compile(r"<[^>]+>")


class UserMiddleware(BaseMiddleware):
    """Foydalanuvchini bazada topadi/yaratadi, bloklanganlarni to‘xtatadi.

    Bot faqat shaxsiy chatlarda ishlaydi — guruh va kanal yangilanishlari e’tiborsiz qoldiriladi.
    """

    def __init__(self, settings: Settings) -> None:
        self.admin_ids = frozenset(settings.admin_ids)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        chat: Chat | None = data.get("event_chat")
        if tg_user is None or tg_user.is_bot:
            return None
        if chat is not None and chat.type != ChatType.PRIVATE:
            return None

        session: AsyncSession = data["session"]
        result = await sync_telegram_user(
            session,
            TelegramProfile(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username,
                language_code=tg_user.language_code,
            ),
            admin_ids=self.admin_ids,
        )
        user = result.user
        structlog.contextvars.bind_contextvars(user_id=user.id)
        try:
            if user.is_blocked:
                await session.commit()
                await self._reject(event)
                return None

            data["user"] = user
            data["user_created"] = result.created
            return await handler(event, data)
        finally:
            structlog.contextvars.unbind_contextvars("user_id")

    @staticmethod
    async def _reject(event: TelegramObject) -> None:
        if not isinstance(event, Update):
            return
        with suppress(TelegramAPIError):
            if event.callback_query is not None:
                await event.callback_query.answer(_TAGS_RE.sub("", texts.BLOCKED), show_alert=True)
            elif event.message is not None:
                await event.message.answer(texts.BLOCKED)
