"""Xatolarni kuzatish (Sentry, ixtiyoriy: `SENTRY_DSN`). Shaxsiy ma’lumot yuborilmaydi:
so‘rov sarlavhalari (initData shu yerda), cookie, so‘rov tanasi va foydalanuvchi ma’lumoti o‘chiriladi."""

from __future__ import annotations

from typing import Any

from marifa import __version__
from marifa.config import Settings
from marifa.infra.redact import redact
from marifa.logging import get_logger

log = get_logger(__name__)


def scrub(event: dict[str, Any], _hint: dict[str, Any] | None = None) -> dict[str, Any]:
    request = event.get("request")
    if isinstance(request, dict):
        for key in ("headers", "cookies", "data", "query_string", "env"):
            request.pop(key, None)
    event.pop("user", None)
    # Bot tokeni Bot API manzilida keladi (breadcrumb, xato matni) — har qanday joyda almashtiriladi.
    return redact(event)


def init_sentry(settings: Settings, component: str) -> bool:
    if settings.sentry_dsn is None:
        return False
    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.sentry_dsn.get_secret_value(),
        environment=settings.environment.value,
        release=f"marifa@{__version__}",
        traces_sample_rate=settings.sentry_traces_sample_rate,
        data_collection={"user_info": False, "http_bodies": [], "stack_frame_variables": False},
        before_send=scrub,  # type: ignore[arg-type]
        before_breadcrumb=lambda crumb, _hint: redact(crumb),
    )
    sentry_sdk.set_tag("component", component)
    log.info("sentry_enabled", component=component)
    return True
