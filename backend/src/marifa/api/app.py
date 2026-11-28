"""FastAPI ilovasi — Telegram Mini App va admin dashboard uchun backend."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from marifa import __version__
from marifa.api.miniapp import mount_miniapp
from marifa.api.routers import (
    admin,
    catalog,
    community,
    gamification,
    health,
    me,
    reading,
    recommendations,
)
from marifa.config import Settings, get_settings
from marifa.db.session import create_engine, create_sessionmaker
from marifa.logging import setup_logging
from marifa.services import recommender


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings.database_url, echo=settings.database_echo)
        app.state.settings = settings
        app.state.sessionmaker = create_sessionmaker(engine)
        try:
            yield
        finally:
            await engine.dispose()

    setup_logging(settings.log_level, settings.log_json)
    app = FastAPI(
        title=f"{settings.app_name} API",
        version=__version__,
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    # AI tavsiyachi (kalit bo‘lmasa — None va faqat qoidaviy tavsiyalar). Testlarda almashtiriladi.
    app.state.ai_recommender = recommender.ai_provider(settings)

    if settings.api_cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.api_cors_origins,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
            allow_credentials=False,
        )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    app.include_router(health.router)
    app.include_router(me.router)
    app.include_router(catalog.router)
    app.include_router(reading.router)
    app.include_router(gamification.router)
    app.include_router(community.router)
    app.include_router(recommendations.router)
    app.include_router(admin.router)
    mount_miniapp(app, settings.miniapp_dir)
    return app
