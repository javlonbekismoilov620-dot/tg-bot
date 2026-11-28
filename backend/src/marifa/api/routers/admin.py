from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from marifa.api.deps import CurrentUser, SessionDep, SettingsDep, require_role
from marifa.core.enums import UserRole
from marifa.services.stats import platform_stats

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

AdminDep = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN))]


class PlatformStatsOut(BaseModel):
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


@router.get("/stats", response_model=PlatformStatsOut)
async def read_stats(_: AdminDep, session: SessionDep, settings: SettingsDep) -> PlatformStatsOut:
    stats = await platform_stats(session, settings.tz)
    return PlatformStatsOut(
        total_users=stats.total_users,
        onboarded_users=stats.onboarded_users,
        new_today=stats.new_today,
        active_7d=stats.active_7d,
        blocked_users=stats.blocked_users,
        coins_issued=stats.coins_issued,
        books=stats.books,
        authors=stats.authors,
        searches_7d=stats.searches_7d,
        zero_result_7d=stats.zero_result_7d,
    )
