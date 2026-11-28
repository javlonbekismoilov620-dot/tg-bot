"""Ommaviy xabarlar: admin yaratadi, bot jarayoni bosqichma-bosqich yuboradi.

* Qabul qiluvchilar — ro‘yxatdan o‘tgan, cheklanmagan va botni bloklamagan kitobxonlar.
* `cursor_user_id` — yuborish to‘xtab qolsa (qayta ishga tushirish), o‘sha joydan davom etadi;
  bir kishiga xabar ikki marta ketmaydi.
* Matn oddiy matn sifatida yuboriladi (HTML talqin qilinmaydi) — xato teg yuborishni buzmaydi.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import AuditAction
from marifa.core.timeutils import utcnow
from marifa.db.models import Broadcast, BroadcastStatus, User
from marifa.services import audit
from marifa.services.exceptions import InvalidInputError

MAX_LENGTH = 4000
ACTIVE = (BroadcastStatus.PENDING.value, BroadcastStatus.SENDING.value)


def _audience():  # type: ignore[no-untyped-def]
    return (
        User.onboarded_at.is_not(None),
        User.is_blocked.is_(False),
        User.bot_blocked_at.is_(None),
    )


async def audience_size(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count(User.id)).where(*_audience())) or 0)


async def create(session: AsyncSession, *, actor: User, text: str) -> Broadcast:
    body = text.strip()
    if not body or len(body) > MAX_LENGTH:
        raise InvalidInputError("text length")
    active = await session.scalar(
        select(func.count(Broadcast.id)).where(Broadcast.status.in_(ACTIVE))
    )
    if active:
        # Bir vaqtda bitta xabar — foydalanuvchilarni ketma-ket xabarlar bilan bezovta qilmaslik.
        raise InvalidInputError("another broadcast is in progress")
    broadcast = Broadcast(author_id=actor.id, text=body, total=await audience_size(session))
    session.add(broadcast)
    await session.flush()
    await audit.record(
        session, AuditAction.BROADCAST_CREATED, actor_id=actor.id, target_type="broadcast",
        target_id=broadcast.id, meta={"length": len(body), "audience": broadcast.total},
    )  # fmt: skip
    return broadcast


async def cancel(session: AsyncSession, *, actor: User, broadcast_id: int) -> Broadcast:
    broadcast = await session.get(Broadcast, broadcast_id, with_for_update=True)
    if broadcast is None:
        raise InvalidInputError("broadcast not found")
    if broadcast.status in ACTIVE:
        broadcast.status = BroadcastStatus.CANCELLED.value
        broadcast.finished_at = utcnow()
        await audit.record(
            session, AuditAction.BROADCAST_CANCELLED, actor_id=actor.id, target_type="broadcast",
            target_id=broadcast_id, meta={"sent": broadcast.sent},
        )  # fmt: skip
        await session.flush()
    return broadcast


async def recent(session: AsyncSession, limit: int = 20) -> Sequence[Broadcast]:
    rows = await session.execute(select(Broadcast).order_by(Broadcast.id.desc()).limit(limit))
    return list(rows.scalars())


async def claim(session: AsyncSession, batch: int) -> tuple[Broadcast, list[User]] | None:
    """Navbatdagi faol xabar va keyingi qabul qiluvchilar (qator qulflanadi — bitta yuboruvchi)."""
    broadcast = await session.scalar(
        select(Broadcast)
        .where(Broadcast.status.in_(ACTIVE))
        .order_by(Broadcast.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if broadcast is None:
        return None
    users = await session.execute(
        select(User)
        .where(User.id > broadcast.cursor_user_id, *_audience())
        .order_by(User.id)
        .limit(batch)
    )
    return broadcast, list(users.scalars())


async def finish(session: AsyncSession, broadcast: Broadcast) -> None:
    broadcast.status = BroadcastStatus.DONE.value
    broadcast.finished_at = utcnow()
    await audit.record(
        session, AuditAction.BROADCAST_SENT, actor_id=broadcast.author_id, target_type="broadcast",
        target_id=broadcast.id, meta={"sent": broadcast.sent, "failed": broadcast.failed},
    )  # fmt: skip
    await session.flush()
