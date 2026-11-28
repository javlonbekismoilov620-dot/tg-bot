"""Admin uchun platforma ko‘rsatkichlari."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.timeutils import to_local, utcnow
from marifa.db.models import User
from marifa.services import coins


@dataclass(frozen=True, slots=True)
class PlatformStats:
    total_users: int
    onboarded_users: int
    new_today: int
    active_7d: int
    blocked_users: int
    coins_issued: int


async def platform_stats(session: AsyncSession, tz: ZoneInfo) -> PlatformStats:
    now = utcnow()
    local_midnight = datetime.combine(to_local(now, tz).date(), time.min, tzinfo=tz)

    row = (
        await session.execute(
            select(
                func.count(User.id),
                func.count(User.onboarded_at),
                func.count(User.id).filter(User.created_at >= local_midnight),
                func.count(User.id).filter(User.last_seen_at >= now - timedelta(days=7)),
                func.count(User.id).filter(User.is_blocked),
            )
        )
    ).one()
    return PlatformStats(
        total_users=row[0],
        onboarded_users=row[1],
        new_today=row[2],
        active_7d=row[3],
        blocked_users=row[4],
        coins_issued=await coins.total_issued(session),
    )
