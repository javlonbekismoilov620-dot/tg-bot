"""Maxfiy qiymatlarni loglar va xato hisobotlaridan olib tashlash.

Telegram bot tokeni (`123456789:AA…`) Bot API manzilida (`/bot<token>/getMe`) keladi — tarmoq
xatolari, traceback’lar yoki Sentry breadcrumb’lari orqali tashqariga chiqib ketmasligi kerak.
"""

from __future__ import annotations

import re
from typing import Any

BOT_TOKEN_RE = re.compile(r"\d{6,12}:[A-Za-z0-9_-]{30,}")
REDACTED = "[REDACTED]"


def redact_text(text: str) -> str:
    return BOT_TOKEN_RE.sub(REDACTED, text)


def redact(value: Any) -> Any:
    """Satrlar, ro‘yxatlar va lug‘atlar ichidagi tokenlarni rekursiv almashtiradi."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return type(value)(redact(item) for item in value)
    return value


def redact_processor(_logger: object, _method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """structlog protsessori: har bir log yozuvi chiqishdan oldin tozalanadi."""
    return redact(event_dict)
