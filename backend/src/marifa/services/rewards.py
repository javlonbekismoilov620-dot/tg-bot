"""Gamifikatsiya hodisalarini qayta ishlash: tangalar, XP, marralar, yutuqlar, kunlik vazifalar.

Har bir handler servis qaytargan hodisalarni shu yerga uzatadi; natija — foydalanuvchiga
ko‘rsatiladigan qisqa xabarlar ro‘yxati (masalan, «+30 🪙 kitob tugatildi»).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from marifa.db.models import User
from marifa.services.events import Event


@dataclass(slots=True)
class Outcome:
    notices: list[str] = field(default_factory=list)


async def process(
    session: AsyncSession,
    user: User,
    events: Sequence[Event],
    *,
    today: date,
    tz: ZoneInfo,
) -> Outcome:
    return Outcome()
