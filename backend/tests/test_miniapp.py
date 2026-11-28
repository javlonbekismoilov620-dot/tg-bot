"""Telegram Mini App integratsiyasi: statik fayllar, xavfsizlik sarlavhalari, bot tugmalari,
API shartnomasi (OpenAPI ↔ TypeScript turlari) va Mini App matnlari tipografiyasi."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from pydantic import ValidationError

from marifa.api.app import create_app
from marifa.api.miniapp import CONTENT_SECURITY_POLICY
from marifa.bot import texts
from marifa.bot.views import screens
from marifa.cli import DEFAULT_OPENAPI, dump_openapi, openapi_spec
from marifa.config import Settings
from marifa.db.models import User
from tests.test_api import auth

MINIAPP = Path(__file__).resolve().parents[2] / "miniapp"


# ───────────────────────────── Statik fayllar ─────────────────────────────


@pytest.fixture
def built_app(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>MARIFA</title>", encoding="utf-8")
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    return tmp_path


async def _get(app, path: str) -> httpx.Response:  # type: ignore[no-untyped-def]
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


async def test_miniapp_is_served_with_security_headers(settings: Settings, built_app: Path) -> None:
    app = create_app(settings.model_copy(update={"miniapp_dir": str(built_app)}))

    page = await _get(app, "/app/")
    assert page.status_code == 200 and "MARIFA" in page.text
    assert page.headers["content-security-policy"] == CONTENT_SECURITY_POLICY
    assert page.headers["cache-control"] == "no-cache"
    assert "x-frame-options" not in page.headers  # Telegram veb-klienti iframe’da ochadi

    asset = await _get(app, "/app/assets/index-abc123.js")
    assert asset.status_code == 200
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert (await _get(app, "/app/../pyproject.toml")).status_code == 404


async def test_miniapp_not_mounted_without_build(settings: Settings, tmp_path: Path) -> None:
    app = create_app(settings.model_copy(update={"miniapp_dir": str(tmp_path / "missing")}))
    assert (await _get(app, "/app/")).status_code == 404
    assert (await _get(app, "/health")).status_code == 200


def test_csp_only_allows_own_origin_and_telegram_sdk() -> None:
    assert "script-src 'self' https://telegram.org" in CONTENT_SECURITY_POLICY
    assert "connect-src 'self'" in CONTENT_SECURITY_POLICY
    assert "unsafe-eval" not in CONTENT_SECURITY_POLICY


# ───────────────────────────── Sozlamalar va bot ─────────────────────────────


def test_miniapp_url_must_be_https(settings: Settings) -> None:
    data = settings.model_dump()
    with pytest.raises(ValidationError):
        Settings(**{**data, "miniapp_url": "http://app.example.uz/app/"})
    assert Settings(**{**data, "miniapp_url": ""}).miniapp_url is None


def _user() -> User:
    return User(
        telegram_id=1, first_name="Javlonbek", display_name="Javlonbek", xp=0, coin_balance=50
    )


def test_main_menu_has_web_app_button_only_when_configured() -> None:
    now = datetime(2026, 11, 28, 9, tzinfo=UTC)
    tz = ZoneInfo("Asia/Tashkent")

    plain = screens.main_menu(_user(), None, now, tz)
    assert all(b.web_app is None for row in plain.markup.inline_keyboard for b in row)  # type: ignore[union-attr]

    with_app = screens.main_menu(_user(), None, now, tz, miniapp_url="https://app.example.uz/app/")
    first = with_app.markup.inline_keyboard[0][0]  # type: ignore[union-attr]
    assert first.text == texts.BTN_OPEN_APP
    assert first.web_app is not None and first.web_app.url == "https://app.example.uz/app/"


# ───────────────────────────── API shartnomasi ─────────────────────────────


def test_openapi_contract_is_up_to_date() -> None:
    """Mini App turlari `miniapp/openapi.json`dan yasaladi — API o‘zgarsa, fayl yangilanishi shart:
    `python -m marifa.cli export-openapi && (cd ../miniapp && npm run gen:api)`."""
    assert DEFAULT_OPENAPI.read_text(encoding="utf-8") == dump_openapi(openapi_spec())


def test_generated_types_match_contract() -> None:
    schema = (MINIAPP / "src" / "api" / "schema.d.ts").read_text(encoding="utf-8")
    for name in openapi_spec()["components"]["schemas"]:
        assert f"{name}:" in schema or f'"{name}":' in schema, name


async def test_api_fields_used_by_miniapp(client: httpx.AsyncClient) -> None:
    headers = auth(4242)
    coins = (await client.get("/api/v1/coins", headers=headers)).json()
    assert coins["balance"] >= 0
    for tx in coins["transactions"]:
        assert tx["label"] and tx["label"] != tx["reason"]

    books = (await client.get("/api/v1/books?q=boburnoma")).json()
    book_id = books["items"][0]["id"]
    detail = (await client.get(f"/api/v1/books/{book_id}")).json()
    assert detail["language_name"] in (None, texts.LANGUAGE_NAMES.get(detail["language"]))

    updated = await client.put(
        f"/api/v1/shelf/{book_id}", json={"status": "reading"}, headers=headers
    )
    assert updated.status_code == 200
    assert isinstance(updated.json()["notices"], list)


# ───────────────────────────── Matnlar ─────────────────────────────


def _miniapp_sources() -> list[Path]:
    return [
        path
        for path in (MINIAPP / "src").rglob("*")
        if path.suffix in {".ts", ".tsx"} and path.name != "schema.d.ts"
    ] + [MINIAPP / "index.html"]


def test_miniapp_texts_use_uzbek_typography() -> None:
    offenders = []
    for path in _miniapp_sources():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if re.search(r"[A-Za-z]['`ʻʼ][A-Za-z]", line) or re.search(r"\b[OoGg]['`]", line):
                offenders.append(f"{path.name}:{number}: {line.strip()}")
    assert offenders == []


def test_miniapp_has_no_secrets_or_external_api_calls() -> None:
    joined = "\n".join(path.read_text(encoding="utf-8") for path in _miniapp_sources())
    for forbidden in ("anthropic", "api_key", "BOT_TOKEN", "sk-ant", "SECRET"):
        assert forbidden.lower() not in joined.lower(), forbidden
    # Faqat o‘z API’miz va Telegram SDK’si.
    urls = set(re.findall(r"https://[\w.-]+", joined))
    assert urls <= {"https://telegram.org", "https://t.me"}, urls
