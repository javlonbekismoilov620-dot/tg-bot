"""Admin uchun platforma ko‘rsatkichlari."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.timeutils import to_local, utcnow
from marifa.db.models import Author, Book, SearchQuery, User
from marifa.services import coins
from marifa.services.catalog import ZeroResultQuery, top_zero_result_queries


@dataclass(frozen=True, slots=True)
class PlatformStats:
    total_users: int
    onboarded_users: int
    new_today: int
    active_7d: int
    blocked_users: int
    coins_issued: int
    books: int
    authors: int
    searches_7d: int
    zero_result_7d: int
    top_zero_queries: tuple[ZeroResultQuery, ...]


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
    week_ago = now - timedelta(days=7)
    searches = (
        await session.execute(
            select(
                func.count(SearchQuery.id),
                func.count(SearchQuery.id).filter(SearchQuery.results_count == 0),
            ).where(SearchQuery.created_at >= week_ago)
        )
    ).one()
    return PlatformStats(
        total_users=row[0],
        onboarded_users=row[1],
        new_today=row[2],
        active_7d=row[3],
        blocked_users=row[4],
        coins_issued=await coins.total_issued(session),
        books=int(await session.scalar(select(func.count(Book.id)).where(Book.is_published)) or 0),
        authors=int(await session.scalar(select(func.count(Author.id))) or 0),
        searches_7d=searches[0],
        zero_result_7d=searches[1],
        top_zero_queries=tuple(await top_zero_result_queries(session, since=week_ago)),
    )
