"""Ilova konfiguratsiyasi.

Barcha maxfiy qiymatlar (bot tokeni, DB paroli, API kalitlari) faqat muhit
o‘zgaruvchilari yoki `.env` fayl orqali beriladi va hech qachon kodga yozilmaydi.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Brend ---
    app_name: str = "MARIFA"

    # --- Umumiy ---
    environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"
    log_json: bool = False
    timezone: str = "Asia/Tashkent"
    secret_key: SecretStr = Field(..., min_length=32)

    # --- Telegram ---
    bot_token: SecretStr
    admin_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)
    support_username: str | None = None
    #: Taklif havolalari uchun (API); bot o‘zi `getMe` orqali biladi.
    bot_username: str | None = None

    # --- Ma’lumotlar bazasi va kesh ---
    database_url: str = "postgresql+asyncpg://marifa:marifa@localhost:5432/marifa"
    database_echo: bool = False
    redis_url: str | None = None

    # --- Xavfsizlik ---
    rate_limit_events: int = 20
    rate_limit_window_seconds: int = 10
    init_data_ttl_seconds: int = 60 * 60 * 24

    # --- AI tavsiyachi ---
    #: `anthropic` — Claude orqali; `none` — faqat qoidaviy tavsiyalar (API kalitisiz ham ishlaydi).
    ai_provider: Literal["anthropic", "none"] = "none"
    anthropic_api_key: SecretStr | None = None
    ai_model: str = "claude-opus-5-5"
    ai_timeout_seconds: float = 45.0
    #: Bir foydalanuvchiga kuniga AI tavsiyalari soni (xarajatni nazorat qilish); keyin — qoidaviy.
    ai_daily_limit: int = 10

    # --- Kuzatuv ---
    #: Sentry DSN (ixtiyoriy). Shaxsiy ma’lumotlar yuborilmaydi (`infra/observability.py`).
    sentry_dsn: SecretStr | None = None
    sentry_traces_sample_rate: float = Field(default=0.0, ge=0.0, le=1.0)

    # --- API ---
    #: Bitta foydalanuvchidan API so‘rovlari chegarasi (oynada).
    api_rate_limit_requests: int = 120
    api_rate_limit_window_seconds: int = 60
    api_cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # --- Telegram Mini App ---
    #: Mini App’ning ommaviy HTTPS manzili (masalan, `https://app.marifa.uz/app/`). Berilsa — bot
    #: menyu tugmasi va bosh menyuda «📱 Ilovani ochish» paydo bo‘ladi.
    miniapp_url: str | None = None
    #: Yig‘ilgan Mini App fayllari (`miniapp/dist`). Berilsa — API ularni `/app/` ostida beradi.
    miniapp_dir: str | None = None

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, value: object) -> object:
        if isinstance(value, str):
            return [int(part) for part in value.replace(" ", "").split(",") if part]
        if isinstance(value, int):
            return [value]
        return value

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def _parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @field_validator("miniapp_url", "miniapp_dir", "sentry_dsn", mode="before")
    @classmethod
    def _empty_to_none(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("miniapp_url")
    @classmethod
    def _validate_miniapp_url(cls, value: str | None) -> str | None:
        # Telegram WebApp tugmalari faqat HTTPS manzillarni qabul qiladi.
        if value is not None and not value.startswith("https://"):
            raise ValueError("MINIAPP_URL https:// bilan boshlanishi kerak")
        return value

    @field_validator("timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        ZoneInfo(value)  # noto‘g‘ri bo‘lsa xato beradi
        return value

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
