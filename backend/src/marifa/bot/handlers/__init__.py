"""Routerlar tartibi muhim: umumiy buyruqlar → onboarding → bo‘limlar → fallback."""

from __future__ import annotations

from functools import lru_cache

from aiogram import Router

from marifa.bot.handlers import (
    achievements,
    admin,
    coins,
    errors,
    fallback,
    goals,
    library,
    menu,
    moderation,
    onboarding,
    profile,
    quiz,
    readers,
    reading_log,
    recommend,
    reviews,
    search,
    settings,
    shelf,
    start,
    stats,
)


@lru_cache(maxsize=1)
def build_root_router() -> Router:
    # aiogram bitta routerni ikki ota-routerga ulashga yo‘l qo‘ymaydi, shu sababli ildiz
    # router jarayon davomida bir marta yaratiladi (bitta jarayon — bitta Dispatcher).
    root = Router(name="root")
    root.include_routers(
        errors.router,
        start.router,
        onboarding.router,
        admin.router,
        moderation.router,
        menu.router,
        library.router,
        shelf.router,
        reading_log.router,
        stats.router,
        goals.router,
        achievements.router,
        readers.router,
        reviews.router,
        quiz.router,
        recommend.router,
        profile.router,
        coins.router,
        settings.router,
        search.router,  # erkin matn → qidiruv (FSM holati yo‘q bo‘lganda)
        fallback.router,
    )
    return root
