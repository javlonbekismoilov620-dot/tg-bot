from __future__ import annotations

import hashlib
import hmac


def telegram_id_fingerprint(telegram_id: int, secret_key: str) -> str:
    """Telegram ID’ning qaytarib bo‘lmaydigan, maxfiy kalitga bog‘langan izi (HMAC-SHA256)."""
    return hmac.new(secret_key.encode(), f"tg:{telegram_id}".encode(), hashlib.sha256).hexdigest()
