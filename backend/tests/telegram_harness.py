"""Botni Telegram serverisiz, oxirigacha (e2e) sinash uchun harness.

`FakeTelegramSession` Bot API so‘rovlarini tarmoqqa yubormaydi — ularni yozib oladi va
real javobga o‘xshash obyekt qaytaradi. `BotHarness` esa foydalanuvchi kabi xabar yuboradi
va tugmalarni *matni bo‘yicha* bosadi — demak, test ko‘rinadigan UI bilan ishlaydi.
"""

from __future__ import annotations

import itertools
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import (
    AnswerCallbackQuery,
    DeleteMessage,
    EditMessageReplyMarkup,
    EditMessageText,
    GetMe,
    SendMessage,
    TelegramMethod,
)
from aiogram.types import InlineKeyboardMarkup, Message, Update, User

BOT_USER = {"id": 42, "is_bot": True, "first_name": "Marifa", "username": "marifa_bot"}


@dataclass
class ScreenState:
    message_id: int
    text: str
    markup: InlineKeyboardMarkup | None
    effect_id: str | None = None

    def buttons(self) -> list[tuple[str, str]]:
        if self.markup is None:
            return []
        return [
            (button.text, button.callback_data or "")
            for row in self.markup.inline_keyboard
            for button in row
        ]


@dataclass
class ChatLog:
    screens: dict[int, ScreenState] = field(default_factory=dict)
    order: list[int] = field(default_factory=list)
    toasts: list[tuple[str | None, bool]] = field(default_factory=list)

    def touch(self, message_id: int) -> None:
        if message_id in self.order:
            self.order.remove(message_id)
        self.order.append(message_id)


class FakeTelegramSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.requests: list[TelegramMethod[Any]] = []
        self.chats: dict[int, ChatLog] = {}
        self._ids = itertools.count(10_000)
        self._callback_chat: dict[str, int] = {}
        #: Botni bloklagan foydalanuvchilar — ularga yuborish `TelegramForbiddenError` beradi.
        self.blocked: set[int] = set()

    def chat(self, chat_id: int) -> ChatLog:
        return self.chats.setdefault(chat_id, ChatLog())

    def register_callback(self, callback_id: str, chat_id: int) -> None:
        self._callback_chat[callback_id] = chat_id

    async def close(self) -> None:
        return None

    async def stream_content(self, *args: Any, **kwargs: Any) -> AsyncGenerator[bytes, None]:
        yield b""

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,  # noqa: ASYNC109
    ) -> Any:
        self.requests.append(method)
        if isinstance(method, SendMessage) and int(method.chat_id) in self.blocked:
            raise TelegramForbiddenError(
                method=method, message="Forbidden: bot was blocked by the user"
            )
        if isinstance(method, SendMessage):
            chat_id = int(method.chat_id)
            message_id = next(self._ids)
            log = self.chat(chat_id)
            log.screens[message_id] = ScreenState(
                message_id, method.text, method.reply_markup, method.message_effect_id
            )
            log.touch(message_id)
            return self._message(bot, chat_id, message_id, method.text, method.reply_markup)
        if isinstance(method, EditMessageText):
            chat_id = int(method.chat_id or 0)
            log = self.chat(chat_id)
            log.screens[method.message_id or 0] = ScreenState(
                method.message_id or 0, method.text, method.reply_markup
            )
            log.touch(method.message_id or 0)
            return self._message(
                bot, chat_id, method.message_id or 0, method.text, method.reply_markup
            )
        if isinstance(method, EditMessageReplyMarkup):
            log = self.chat(int(method.chat_id or 0))
            if (screen := log.screens.get(method.message_id or 0)) is not None:
                screen.markup = method.reply_markup
            return True
        if isinstance(method, DeleteMessage):
            log = self.chat(int(method.chat_id))
            log.screens.pop(method.message_id, None)
            if method.message_id in log.order:
                log.order.remove(method.message_id)
            return True
        if isinstance(method, GetMe):
            return User.model_validate(BOT_USER)
        if isinstance(method, AnswerCallbackQuery):
            chat_id = self._callback_chat.get(method.callback_query_id)
            if chat_id is not None:
                self.chat(chat_id).toasts.append((method.text, bool(method.show_alert)))
            return True
        return True

    @staticmethod
    def _message(bot: Bot, chat_id: int, message_id: int, text: str, markup: Any) -> Message:
        return Message.model_validate(
            {
                "message_id": message_id,
                "date": datetime.now(UTC),
                "chat": {"id": chat_id, "type": "private"},
                "from": BOT_USER,
                "text": text,
                "reply_markup": markup.model_dump() if markup is not None else None,
            },
            context={"bot": bot},
        )


class BotHarness:
    def __init__(self, dp: Dispatcher, bot: Bot, fake: FakeTelegramSession) -> None:
        self.dp = dp
        self.bot = bot
        self.fake = fake
        self._update_ids = itertools.count(1)

    # ---------- foydalanuvchi harakatlari ----------

    @staticmethod
    def tg_user(user_id: int, first_name: str = "Javlonbek", **extra: Any) -> dict[str, Any]:
        return {
            "id": user_id,
            "is_bot": False,
            "first_name": first_name,
            "username": f"user{user_id}",
            **extra,
        }

    async def send(
        self, user_id: int, text: str, *, chat_type: str = "private", **user: Any
    ) -> None:
        update_id = next(self._update_ids)
        message: dict[str, Any] = {
            "message_id": update_id,
            "date": datetime.now(UTC),
            "chat": {"id": user_id, "type": chat_type},
            "from": self.tg_user(user_id, **user),
            "text": text,
        }
        if text.startswith("/"):
            command = text.split()[0]
            message["entities"] = [{"type": "bot_command", "offset": 0, "length": len(command)}]
        await self._feed({"update_id": update_id, "message": message})

    async def send_sticker(self, user_id: int) -> None:
        update_id = next(self._update_ids)
        message = {
            "message_id": update_id,
            "date": datetime.now(UTC),
            "chat": {"id": user_id, "type": "private"},
            "from": self.tg_user(user_id),
            "sticker": {
                "file_id": "s",
                "file_unique_id": "s",
                "type": "regular",
                "width": 512,
                "height": 512,
                "is_animated": False,
                "is_video": False,
            },
        }
        await self._feed({"update_id": update_id, "message": message})

    async def click(self, user_id: int, label: str, **user: Any) -> None:
        """Eng so‘nggi ekrandagi `label` matnli tugmani bosadi."""
        screen, data = self._find_button(user_id, label)
        await self.press(user_id, data, screen, **user)

    async def press(
        self, user_id: int, data: str, screen: ScreenState | None = None, **user: Any
    ) -> None:
        screen = screen or self.last(user_id)
        update_id = next(self._update_ids)
        callback_id = f"cb{update_id}"
        self.fake.register_callback(callback_id, user_id)
        await self._feed(
            {
                "update_id": update_id,
                "callback_query": {
                    "id": callback_id,
                    "from": self.tg_user(user_id, **user),
                    "chat_instance": "test",
                    "data": data,
                    "message": {
                        "message_id": screen.message_id,
                        "date": datetime.now(UTC),
                        "chat": {"id": user_id, "type": "private"},
                        "from": BOT_USER,
                        "text": screen.text,
                    },
                },
            }
        )

    # ---------- kuzatish ----------

    def last(self, user_id: int) -> ScreenState:
        log = self.fake.chat(user_id)
        assert log.order, "bot hali hech narsa yubormagan"
        return log.screens[log.order[-1]]

    def last_text(self, user_id: int) -> str:
        return self.last(user_id).text

    def last_toast(self, user_id: int) -> tuple[str | None, bool]:
        toasts = self.fake.chat(user_id).toasts
        assert toasts, "callback javobi yo‘q"
        return toasts[-1]

    def labels(self, user_id: int) -> list[str]:
        return [text for text, _ in self.last(user_id).buttons()]

    def _find_button(self, user_id: int, label: str) -> tuple[ScreenState, str]:
        log = self.fake.chat(user_id)
        for message_id in reversed(log.order):
            screen = log.screens[message_id]
            for text, data in screen.buttons():
                if text == label:
                    return screen, data
        available = [text for mid in log.order for text, _ in log.screens[mid].buttons()]
        raise AssertionError(f"«{label}» tugmasi topilmadi. Mavjud: {available}")

    async def _feed(self, raw: dict[str, Any]) -> None:
        update = Update.model_validate(raw, context={"bot": self.bot})
        await self.dp.feed_update(self.bot, update)
