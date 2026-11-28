"""Foydalanuvchi kiritgan ma’lumotlarni tekshirish."""

from __future__ import annotations

import re

DISPLAY_NAME_MIN = 2
DISPLAY_NAME_MAX = 32

# Harflar (har qanday alifbo), ular orasida bitta bo‘shliq, defis yoki apostrof.
_NAME_RE = re.compile(r"^[^\W\d_]+(?:[ \-'‘’ʻʼ`][^\W\d_]+)*$")
_SPACES_RE = re.compile(r"\s+")


def normalize_display_name(raw: str) -> str | None:
    """Ismni tozalaydi va tekshiradi. Yaroqsiz bo‘lsa `None` qaytaradi."""
    value = _SPACES_RE.sub(" ", raw).strip()
    if not DISPLAY_NAME_MIN <= len(value) <= DISPLAY_NAME_MAX:
        return None
    if not _NAME_RE.match(value):
        return None
    return value


def parse_positive_int(raw: str) -> int | None:
    value = raw.strip().replace(" ", "").replace("_", "")
    if not (value.isascii() and value.isdigit()) or len(value) > 7:
        return None
    number = int(value)
    return number if number > 0 else None
