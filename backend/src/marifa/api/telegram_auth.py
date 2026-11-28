"""Telegram Mini App `initData`ni serverda kriptografik tekshirish.

Algoritm (https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app):
    secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)
    hash       = hex(HMAC_SHA256(key=secret_key, msg=data_check_string))
`data_check_string` — `hash`dan tashqari barcha maydonlar, kalit bo‘yicha saralangan,
`key=value` ko‘rinishida `\\n` bilan birlashtirilgan.

Frontend yuborgan foydalanuvchi ID’siga hech qachon to‘g‘ridan-to‘g‘ri ishonilmaydi:
foydalanuvchi faqat imzo to‘g‘ri va `auth_date` yangi bo‘lsa aniqlanadi.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

#: Kelajakdagi `auth_date` uchun soat farqiga ruxsat (soniya).
CLOCK_SKEW_SECONDS = 60


class InitDataError(ValueError):
    """initData yaroqsiz: imzo noto‘g‘ri, muddati o‘tgan yoki format buzilgan."""


@dataclass(frozen=True, slots=True)
class WebAppUser:
    id: int
    first_name: str
    last_name: str | None
    username: str | None
    language_code: str | None
    photo_url: str | None


@dataclass(frozen=True, slots=True)
class InitData:
    user: WebAppUser
    auth_date: int
    query_id: str | None
    start_param: str | None


def _secret_key(bot_token: str) -> bytes:
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    """Berilgan maydonlar uchun `hash` hisoblaydi (testlar va lokal ishlab chiqish uchun)."""
    data_check_string = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
    return hmac.new(_secret_key(bot_token), data_check_string.encode(), hashlib.sha256).hexdigest()


def verify_init_data(
    raw: str, bot_token: str, *, max_age_seconds: int, now: float | None = None
) -> InitData:
    if not raw or len(raw) > 8192:
        raise InitDataError("empty or too long")

    pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=False)
    fields: dict[str, str] = {}
    for key, value in pairs:
        if key in fields:
            raise InitDataError("duplicate field")
        fields[key] = value

    received_hash = fields.pop("hash", None)
    if not received_hash:
        raise InitDataError("hash missing")

    expected = sign_init_data(fields, bot_token)
    if not hmac.compare_digest(expected, received_hash):
        raise InitDataError("bad signature")

    try:
        auth_date = int(fields["auth_date"])
    except (KeyError, ValueError) as exc:
        raise InitDataError("auth_date missing") from exc

    current = time.time() if now is None else now
    if auth_date > current + CLOCK_SKEW_SECONDS:
        raise InitDataError("auth_date in the future")
    if current - auth_date > max_age_seconds:
        raise InitDataError("init data expired")

    try:
        raw_user = json.loads(fields["user"])
        user = WebAppUser(
            id=int(raw_user["id"]),
            first_name=str(raw_user.get("first_name") or ""),
            last_name=raw_user.get("last_name"),
            username=raw_user.get("username"),
            language_code=raw_user.get("language_code"),
            photo_url=raw_user.get("photo_url"),
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise InitDataError("user missing or malformed") from exc

    return InitData(
        user=user,
        auth_date=auth_date,
        query_id=fields.get("query_id"),
        start_param=fields.get("start_param"),
    )
