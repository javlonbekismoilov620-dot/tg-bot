from __future__ import annotations

from fastapi import APIRouter

from marifa.api.deps import CurrentUserDep, SessionDep
from marifa.api.schemas import CategoryOut, GoalOut, LevelOut, MeOut
from marifa.core.levels import level_for_xp
from marifa.services import goals, users

router = APIRouter(prefix="/api/v1", tags=["me"])


@router.get("/me", response_model=MeOut)
async def read_me(current: CurrentUserDep, session: SessionDep) -> MeOut:
    user = await users.load_with_favorites(session, current.user.id)
    goal = await goals.get_active_goal(session, user.id)
    progress = level_for_xp(user.xp)
    return MeOut(
        id=user.id,
        telegram_id=user.telegram_id,
        name=user.name,
        username=user.username,
        photo_url=current.init_data.user.photo_url,
        role=user.role,
        is_onboarded=user.is_onboarded,
        coin_balance=user.coin_balance,
        level=LevelOut(
            number=progress.level.number,
            title=progress.level.title,
            emoji=progress.level.emoji,
            xp=progress.xp,
            next_level_xp=progress.next_level.min_xp if progress.next_level else None,
            percent_to_next=progress.percent_to_next,
        ),
        interests=list(user.interests),
        favorite_categories=[
            CategoryOut(id=c.id, slug=c.slug, name=c.name, emoji=c.emoji)
            for c in user.favorite_categories
        ],
        goal=(
            GoalOut(
                period=goal.period,
                unit=goal.unit,
                target=goal.target,
                preset_code=goal.preset_code,
            )
            if goal
            else None
        ),
        is_profile_public=user.is_profile_public,
        show_in_leaderboard=user.show_in_leaderboard,
        member_since=user.created_at,
        profile_frame=user.profile_frame,
        profile_badge=user.profile_badge,
        reminder_time=user.reminder_time.strftime("%H:%M") if user.reminder_time else None,
    )
