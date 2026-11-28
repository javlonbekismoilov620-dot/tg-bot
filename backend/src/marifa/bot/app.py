"""Bot va Dispatcher’ni yig‘ish hamda ishga tushirish."""

from __future__ import annotations

import asyncio
import signal
from contextlib import suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllPrivateChats,
    MenuButtonCommands,
    MenuButtonWebApp,
    WebAppInfo,
)
from aiogram.utils.callback_answer import CallbackAnswerMiddleware
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.bot import texts
from marifa.bot.handlers import build_root_router
from marifa.bot.middlewares.db import DbSessionMiddleware
from marifa.bot.middlewares.throttling import ThrottlingMiddleware
from marifa.bot.middlewares.user import UserMiddleware
from marifa.bot.scheduler import broadcast_loop, reminder_loop
from marifa.config import Settings, get_settings
from marifa.db.session import create_engine, create_sessionmaker
from marifa.infra.observability import init_sentry
from marifa.infra.ratelimit import MemoryRateLimiter, RateLimiter, RedisRateLimiter
from marifa.logging import get_logger, setup_logging
from marifa.services import recommender

log = get_logger(__name__)

FSM_TTL_SECONDS = 60 * 60 * 24 * 7


def create_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def build_dispatcher(
    *,
    settings: Settings,
    sessionmaker: async_sessionmaker[AsyncSession],
    storage: BaseStorage,
    rate_limiter: RateLimiter,
) -> Dispatcher:
    dp = Dispatcher(storage=storage, settings=settings)
    # AI tavsiyachi (kalit sozlanmagan bo‘lsa — None, faqat qoidaviy tavsiyalar).
    dp["ai_recommender"] = recommender.ai_provider(settings)

    # Tartib: arzon tekshiruvlar birinchi — rate limit → DB sessiya → foydalanuvchi.
    dp.update.outer_middleware(ThrottlingMiddleware(rate_limiter))
    dp.update.outer_middleware(DbSessionMiddleware(sessionmaker))
    dp.update.outer_middleware(UserMiddleware(settings))
    dp.callback_query.middleware(CallbackAnswerMiddleware())

    dp.include_router(build_root_router())
    return dp


async def configure_bot_profile(bot: Bot, settings: Settings) -> None:
    """Buyruqlar menyusi, tavsif va Mini App tugmasi. Xato bo‘lsa ishga tushish to‘xtamaydi."""
    commands = [BotCommand(command=name, description=desc) for name, desc in texts.COMMANDS]
    menu_button: MenuButtonWebApp | MenuButtonCommands = MenuButtonCommands()
    if settings.miniapp_url:
        menu_button = MenuButtonWebApp(
            text=texts.MENU_BUTTON_APP, web_app=WebAppInfo(url=settings.miniapp_url)
        )
    try:
        await bot.set_my_commands(commands, scope=BotCommandScopeAllPrivateChats())
        await bot.set_my_short_description(texts.fmt(texts.BOT_SHORT_DESCRIPTION))
        await bot.set_my_description(texts.fmt(texts.BOT_DESCRIPTION))
        await bot.set_chat_menu_button(menu_button=menu_button)
    except TelegramAPIError as exc:
        log.warning("bot_profile_update_failed", error=str(exc))


def build_webhook_app(dp: Dispatcher, bot: Bot, settings: Settings) -> web.Application:
    """Webhook server: Telegram faqat maxfiy token bilan kirita oladi (aks holda 401)."""
    secret = settings.webhook_secret.get_secret_value() if settings.webhook_secret else None
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=secret).register(
        app, path=settings.webhook_path
    )

    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    app.router.add_get("/telegram/health", health)
    setup_application(app, dp, bot=bot)
    return app


async def _serve_webhook(dp: Dispatcher, bot: Bot, settings: Settings) -> None:
    runner = web.AppRunner(build_webhook_app(dp, bot, settings), access_log=None)
    await runner.setup()
    await web.TCPSite(runner, settings.webhook_host, settings.webhook_port).start()
    secret = settings.webhook_secret.get_secret_value() if settings.webhook_secret else None
    await bot.set_webhook(
        url=settings.webhook_url or "",
        secret_token=secret,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=False,
    )
    log.info("webhook_listening", port=settings.webhook_port, path=settings.webhook_path)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):  # `docker stop` — toza to‘xtash
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop.set)
    try:
        await stop.wait()
    finally:
        # Webhook o‘chirilmaydi: qayta ishga tushish vaqtida yangilanishlar Telegram’da navbatda turadi.
        await runner.cleanup()


async def run() -> None:
    settings = get_settings()
    setup_logging(settings.log_level, settings.log_json)
    init_sentry(settings, "bot")

    engine = create_engine(settings.database_url, echo=settings.database_echo)
    sessionmaker = create_sessionmaker(engine)

    redis: Redis | None = Redis.from_url(settings.redis_url) if settings.redis_url else None
    storage: BaseStorage
    rate_limiter: RateLimiter
    if redis is not None:
        storage = RedisStorage(redis, state_ttl=FSM_TTL_SECONDS, data_ttl=FSM_TTL_SECONDS)
        rate_limiter = RedisRateLimiter(
            redis, settings.rate_limit_events, settings.rate_limit_window_seconds
        )
    else:
        log.warning("redis_not_configured", detail="MemoryStorage ishlatilmoqda (faqat dev uchun)")
        storage = MemoryStorage()
        rate_limiter = MemoryRateLimiter(
            settings.rate_limit_events, settings.rate_limit_window_seconds
        )

    bot = create_bot(settings)
    dp = build_dispatcher(
        settings=settings, sessionmaker=sessionmaker, storage=storage, rate_limiter=rate_limiter
    )

    try:
        me = await bot.get_me()
        log.info(
            "bot_starting",
            username=me.username,
            environment=settings.environment.value,
            mode=settings.bot_mode,
        )
        await configure_bot_profile(bot, settings)
        background = [
            asyncio.create_task(reminder_loop(bot, sessionmaker, settings)),
            asyncio.create_task(broadcast_loop(bot, sessionmaker)),
        ]
        try:
            if settings.bot_mode == "webhook":
                await _serve_webhook(dp, bot, settings)
            else:
                await bot.delete_webhook(drop_pending_updates=False)
                await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        finally:
            for task in background:
                task.cancel()
    finally:
        await dp.storage.close()
        await bot.session.close()
        await engine.dispose()
        if redis is not None:
            with suppress(Exception):
                await redis.aclose()


def main() -> None:
    with suppress(KeyboardInterrupt):
        asyncio.run(run())
