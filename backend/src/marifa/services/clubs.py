"""Kitobxonlik klublari va marafonlar."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.timeutils import utcnow
from marifa.db.models import (
    Club,
    ClubMember,
    Marathon,
    MarathonParticipant,
    ReadingLog,
    ShelfEntry,
    ShelfStatus,
    User,
)
from marifa.services.exceptions import InvalidInputError

# ───────────────────────────── Klublar ─────────────────────────────


@dataclass(frozen=True, slots=True)
class ClubRow:
    club: Club
    members: int


async def list_clubs(session: AsyncSession) -> Sequence[ClubRow]:
    members = (
        select(ClubMember.club_id, func.count(ClubMember.user_id).label("n"))
        .group_by(ClubMember.club_id)
        .subquery()
    )
    rows = await session.execute(
        select(Club, func.coalesce(members.c.n, 0))
        .outerjoin(members, members.c.club_id == Club.id)
        .where(Club.is_active)
        .order_by(func.coalesce(members.c.n, 0).desc(), Club.name)
    )
    return [ClubRow(club=c, members=int(n)) for c, n in rows.all()]


async def get_club(session: AsyncSession, club_id: int) -> Club | None:
    club = await session.get(Club, club_id)
    return club if club is not None and club.is_active else None


async def members_count(session: AsyncSession, club_id: int) -> int:
    value = await session.scalar(
        select(func.count(ClubMember.user_id)).where(ClubMember.club_id == club_id)
    )
    return int(value or 0)


async def is_member(session: AsyncSession, club_id: int, user_id: int) -> bool:
    return (
        await session.scalar(
            select(func.count()).where(ClubMember.club_id == club_id, ClubMember.user_id == user_id)
        )
    ) > 0


async def toggle_membership(session: AsyncSession, club_id: int, user_id: int) -> bool:
    """A’zo bo‘lmasa qo‘shadi, bo‘lsa chiqaradi. Natija — endi a’zomi."""
    if await get_club(session, club_id) is None:
        raise InvalidInputError("club not found")
    if await is_member(session, club_id, user_id):
        await session.execute(
            delete(ClubMember).where(ClubMember.club_id == club_id, ClubMember.user_id == user_id)
        )
        return False
    await session.execute(
        insert(ClubMember).values(club_id=club_id, user_id=user_id).on_conflict_do_nothing()
    )
    return True


# ───────────────────────────── Marafonlar ─────────────────────────────


async def list_marathons(session: AsyncSession, today: date) -> Sequence[Marathon]:
    """Davom etayotgan va boshlanishi kutilayotgan marafonlar."""
    rows = await session.execute(
        select(Marathon)
        .where(Marathon.is_active, Marathon.ends_on >= today)
        .order_by(Marathon.starts_on, Marathon.id)
    )
    return rows.scalars().all()


async def get_marathon(session: AsyncSession, marathon_id: int) -> Marathon | None:
    marathon = await session.get(Marathon, marathon_id)
    return marathon if marathon is not None and marathon.is_active else None


async def participant(
    session: AsyncSession, marathon_id: int, user_id: int
) -> MarathonParticipant | None:
    return await session.get(MarathonParticipant, (marathon_id, user_id))


async def join(session: AsyncSession, marathon: Marathon, user_id: int, today: date) -> bool:
    if today > marathon.ends_on:
        raise InvalidInputError("marathon finished")
    inserted = (
        await session.execute(
            insert(MarathonParticipant)
            .values(marathon_id=marathon.id, user_id=user_id)
            .on_conflict_do_nothing()
            .returning(MarathonParticipant.user_id)
        )
    ).scalar_one_or_none()
    return inserted is not None


async def progress(session: AsyncSession, marathon: Marathon, user_id: int, tz: ZoneInfo) -> int:
    if marathon.unit == "pages":
        value = await session.scalar(
            select(func.coalesce(func.sum(ReadingLog.pages), 0)).where(
                ReadingLog.user_id == user_id,
                ReadingLog.logged_on.between(marathon.starts_on, marathon.ends_on),
            )
        )
        return int(value or 0)
    start = datetime.combine(marathon.starts_on, time.min, tzinfo=tz)
    end = datetime.combine(marathon.ends_on + timedelta(days=1), time.min, tzinfo=tz)
    value = await session.scalar(
        select(func.count(ShelfEntry.id)).where(
            ShelfEntry.user_id == user_id,
            ShelfEntry.status == ShelfStatus.FINISHED,
            ShelfEntry.verified,
            ShelfEntry.finished_at >= start,
            ShelfEntry.finished_at < end,
        )
    )
    return int(value or 0)


async def participants_count(session: AsyncSession, marathon_id: int) -> int:
    value = await session.scalar(
        select(func.count(MarathonParticipant.user_id)).where(
            MarathonParticipant.marathon_id == marathon_id
        )
    )
    return int(value or 0)


@dataclass(frozen=True, slots=True)
class Standing:
    user: User
    value: int


async def standings(
    session: AsyncSession, marathon: Marathon, tz: ZoneInfo, limit: int = 5
) -> list[Standing]:
    """Ommaviy profilli ishtirokchilar orasida yetakchilar."""
    rows = await session.execute(
        select(User)
        .join(MarathonParticipant, MarathonParticipant.user_id == User.id)
        .where(MarathonParticipant.marathon_id == marathon.id, User.is_profile_public)
    )
    result = [
        Standing(user, await progress(session, marathon, user.id, tz)) for user in rows.scalars()
    ]
    result.sort(key=lambda s: (-s.value, s.user.id))
    return [s for s in result if s.value > 0][:limit]


async def completed_now(
    session: AsyncSession, user_id: int, today: date, tz: ZoneInfo
) -> list[Marathon]:
    """Foydalanuvchi qatnashayotgan va hozir marrasiga yetgan marafonlar (bir marta)."""
    rows = await session.execute(
        select(Marathon, MarathonParticipant)
        .join(MarathonParticipant, MarathonParticipant.marathon_id == Marathon.id)
        .where(
            MarathonParticipant.user_id == user_id,
            MarathonParticipant.completed_at.is_(None),
            Marathon.is_active,
            Marathon.starts_on <= today,
            Marathon.ends_on >= today,
        )
    )
    done = []
    for marathon, entry in rows.all():
        if await progress(session, marathon, user_id, tz) >= marathon.target:
            entry.completed_at = utcnow()
            done.append(marathon)
    await session.flush()
    return done


async def create_marathon(
    session: AsyncSession,
    *,
    slug: str,
    title: str,
    unit: str,
    target: int,
    starts_on: date,
    ends_on: date,
    reward_coins: int,
    description: str | None = None,
) -> Marathon:
    if unit not in {"pages", "books"} or target <= 0 or ends_on < starts_on:
        raise InvalidInputError("invalid marathon")
    marathon = Marathon(
        slug=slug, title=title, unit=unit, target=target, starts_on=starts_on, ends_on=ends_on,
        reward_coins=reward_coins, description=description,
    )  # fmt: skip
    session.add(marathon)
    await session.flush()
    return marathon


async def create_club(
    session: AsyncSession,
    *,
    slug: str,
    name: str,
    description: str | None = None,
    telegram_url: str | None = None,
) -> Club:
    if telegram_url is not None and not telegram_url.startswith("https://t.me/"):
        raise InvalidInputError("telegram url")
    club = Club(slug=slug, name=name, description=description, telegram_url=telegram_url)
    session.add(club)
    await session.flush()
    return club
