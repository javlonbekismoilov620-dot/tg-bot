from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import AuditAction
from marifa.db.models import AuditLog


async def record(
    session: AsyncSession,
    action: AuditAction,
    *,
    actor_id: int | None = None,
    target_type: str | None = None,
    target_id: str | int | None = None,
    meta: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action.value,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        meta=meta or {},
    )
    session.add(entry)
    await session.flush()
    return entry
