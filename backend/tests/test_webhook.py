"""Production webhook rejimi: maxfiy token tekshiruvi, sog‘liq tekshiruvi va sozlamalar validatsiyasi."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest
from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp.test_utils import TestClient, TestServer
from pydantic import SecretStr, ValidationError

from marifa.bot.app import build_webhook_app
from marifa.config import Settings
from tests.telegram_harness import BotHarness

SECRET = "s3cret_token-for-tests-0123456789"


def webhook_settings(settings: Settings) -> Settings:
    return settings.model_copy(
        update={
            "bot_mode": "webhook",
            "webhook_base_url": "https://app.example.uz",
            "webhook_secret": SecretStr(SECRET),
        }
    )


def start_update(update_id: int, user_id: int) -> dict[str, object]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "date": int(datetime.now(UTC).timestamp()),
            "chat": {"id": user_id, "type": "private"},
            "from": {"id": user_id, "is_bot": False, "first_name": "Kitobxon"},
            "text": "/start",
            "entities": [{"type": "bot_command", "offset": 0, "length": 6}],
        },
    }


async def test_webhook_requires_secret_token(
    _dispatcher: tuple[Dispatcher, MemoryStorage], harness: BotHarness, settings: Settings
) -> None:
    dp, _ = _dispatcher
    config = webhook_settings(settings)
    assert config.webhook_url == "https://app.example.uz/telegram/webhook"
    app = build_webhook_app(dp, harness.bot, config)
    async with TestClient(TestServer(app)) as client:
        health = await client.get("/telegram/health")
        assert health.status == 200 and (await health.json()) == {"status": "ok"}

        no_token = await client.post(config.webhook_path, json=start_update(1, 7101))
        assert no_token.status == 401
        wrong = await client.post(
            config.webhook_path,
            json=start_update(2, 7101),
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-token-value-000000"},
        )
        assert wrong.status == 401
        assert not harness.fake.chat(7101).order  # soxta so‘rov qayta ishlanmadi

        ok = await client.post(
            config.webhook_path,
            json=start_update(3, 7102),
            headers={"X-Telegram-Bot-Api-Secret-Token": SECRET},
        )
        assert ok.status == 200
        for _ in range(50):  # yangilanish fonda qayta ishlanadi
            if harness.fake.chat(7102).order:
                break
            await asyncio.sleep(0.05)
        assert harness.fake.chat(7102).order, "bot /start’ga javob bermadi"


@pytest.mark.parametrize(
    ("update", "message"),
    [
        ({"webhook_base_url": None}, "WEBHOOK_BASE_URL"),
        ({"webhook_base_url": "http://app.example.uz"}, "WEBHOOK_BASE_URL"),
        ({"webhook_secret": None}, "WEBHOOK_SECRET"),
        ({"webhook_secret": "short"}, "WEBHOOK_SECRET"),
        ({"webhook_secret": "has spaces in the secret value!"}, "WEBHOOK_SECRET"),
        ({"webhook_path": "telegram"}, "WEBHOOK_PATH"),
    ],
)
def test_webhook_settings_are_validated(
    settings: Settings, update: dict[str, object], message: str
) -> None:
    data = {
        **settings.model_dump(),
        "bot_mode": "webhook",
        "webhook_base_url": "https://app.example.uz",
        "webhook_secret": SECRET,
        **update,
    }
    with pytest.raises(ValidationError, match=message):
        Settings(**data)


def test_polling_needs_no_webhook_settings(settings: Settings) -> None:
    assert settings.bot_mode == "polling" and settings.webhook_url is None
