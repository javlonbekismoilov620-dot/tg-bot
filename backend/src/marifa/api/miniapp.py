"""Yig‘ilgan Telegram Mini App fayllarini `/app/` ostida berish (API bilan bir domen — CORS kerak emas)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from marifa.logging import get_logger

log = get_logger(__name__)

MOUNT_PATH = "/app"

#: Mini App sahifasi uchun qat’iy CSP: skriptlar faqat o‘zimizdan va Telegram SDK’sidan,
#: so‘rovlar faqat shu domenga. Telegram veb-klienti ilovani iframe ichida ochadi.
CONTENT_SECURITY_POLICY = "; ".join(
    (
        "default-src 'self'",
        "script-src 'self' https://telegram.org",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: https:",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors https://web.telegram.org https://*.telegram.org",
    )
)


class MiniAppFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if path.startswith("assets/"):
            # Vite fayl nomlariga hash qo‘shadi — bunday fayllar hech qachon o‘zgarmaydi.
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
            response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        return response


def mount_miniapp(app: FastAPI, directory: str | None) -> bool:
    if not directory:
        return False
    path = Path(directory)
    if not (path / "index.html").is_file():
        log.warning("miniapp_not_built", directory=str(path))
        return False
    app.mount(MOUNT_PATH, MiniAppFiles(directory=path, html=True), name="miniapp")
    return True
