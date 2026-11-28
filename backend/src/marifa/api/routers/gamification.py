"""Marralar, yutuqlar, kunlik vazifalar, tangalar, do‘kon va sozlamalar API."""

from __future__ import annotations

from datetime import datetime, time

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from marifa.api.deps import CurrentUserDep, SessionDep, SettingsDep
from marifa.bot import texts
from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit
from marifa.core.goals import GoalValidationError, validate_custom_goal
from marifa.core.shop import SHOP_ITEMS, ItemKind
from marifa.core.timeutils import local_today
from marifa.db.models import GoalCompletion
from marifa.services import (
    achievements,
    coins,
    daily_tasks,
    goals,
    reading_stats,
    rewards,
    shop,
    users,
)
from marifa.services.events import GoalsChecked
from marifa.services.exceptions import InsufficientCoinsError, InvalidInputError

router = APIRouter(prefix="/api/v1", tags=["gamification"])


class ActiveGoalOut(BaseModel):
    id: int
    period: str
    unit: str
    target: int
    current: int
    percent: int
    done: bool


class GoalsOut(BaseModel):
    items: list[ActiveGoalOut]
    completed_total: int


class GoalIn(BaseModel):
    period: GoalPeriod
    unit: GoalUnit
    target: int = Field(gt=0)


class AchievementOut(BaseModel):
    code: str
    emoji: str
    title: str
    description: str
    tier: str
    threshold: int
    progress: int
    unlocked_at: datetime | None


class TaskOut(BaseModel):
    code: str
    emoji: str
    title: str
    coins: int
    done: bool
    progress: str | None


class TransactionOut(BaseModel):
    amount: int
    balance_after: int
    reason: str
    #: Sababning o‘zbekcha nomi (bot bilan bir xil).
    label: str
    description: str | None
    created_at: datetime


class CoinsOut(BaseModel):
    balance: int
    transactions: list[TransactionOut]


class ShopItemOut(BaseModel):
    code: str
    kind: str
    emoji: str
    title: str
    price: int
    owned: bool
    worn: bool


class SettingsIn(BaseModel):
    display_name: str | None = None
    reminder_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$|^off$")
    is_profile_public: bool | None = None
    show_in_leaderboard: bool | None = None


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(422, detail)


@router.get("/goals", response_model=GoalsOut)
async def list_goals(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> GoalsOut:
    today = local_today(settings.tz)
    await rewards.process(
        session, current.user, [GoalsChecked(current.user.id, today)], today=today, tz=settings.tz
    )
    items = []
    for goal in await goals.list_active(session, current.user.id):
        p = await reading_stats.goal_progress(session, goal, today, settings.tz)
        items.append(
            ActiveGoalOut(
                id=goal.id, period=goal.period, unit=goal.unit, target=goal.target,
                current=p.current, percent=p.percent, done=p.done,
            )
        )  # fmt: skip
    completed = await session.scalar(
        select(func.count(GoalCompletion.id)).where(GoalCompletion.user_id == current.user.id)
    )
    return GoalsOut(items=items, completed_total=int(completed or 0))


@router.post("/goals", response_model=GoalsOut, status_code=status.HTTP_201_CREATED)
async def create_goal(
    body: GoalIn, current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> GoalsOut:
    try:
        spec = validate_custom_goal(body.period, body.unit, body.target)
        await goals.set_main_goal(session, current.user.id, spec)
    except GoalValidationError as exc:
        raise _unprocessable(f"target must be within [{exc.low}, {exc.high}]") from exc
    except InvalidInputError as exc:
        raise _unprocessable("too many active goals") from exc
    return await list_goals(current, session, settings)


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_goal(goal_id: int, current: CurrentUserDep, session: SessionDep) -> None:
    if not await goals.archive_goal(session, current.user.id, goal_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "goal not found")


@router.get("/achievements", response_model=list[AchievementOut])
async def list_achievements(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> list[AchievementOut]:
    states = await achievements.overview(session, current.user.id, local_today(settings.tz))
    return [
        AchievementOut(
            code=s.achievement.code, emoji=s.achievement.emoji, title=s.achievement.title,
            description=s.achievement.description, tier=s.achievement.tier.value,
            threshold=s.achievement.threshold, progress=s.progress, unlocked_at=s.unlocked_at,
        )
        for s in states
    ]  # fmt: skip


@router.get("/tasks/today", response_model=list[TaskOut])
async def today_tasks(
    current: CurrentUserDep, session: SessionDep, settings: SettingsDep
) -> list[TaskOut]:
    states = await daily_tasks.today(session, current.user.id, local_today(settings.tz))
    return [
        TaskOut(
            code=s.task.code, emoji=s.task.emoji, title=s.task.title, coins=s.task.coins,
            done=s.done, progress=s.progress,
        )
        for s in states
    ]  # fmt: skip


def _reason_label(reason: str) -> str:
    try:
        return texts.COIN_REASONS[CoinReason(reason)]
    except (ValueError, KeyError):
        return reason


@router.get("/coins", response_model=CoinsOut)
async def read_coins(current: CurrentUserDep, session: SessionDep) -> CoinsOut:
    txs = await coins.recent_transactions(session, current.user.id, limit=20)
    return CoinsOut(
        balance=current.user.coin_balance,
        transactions=[
            TransactionOut(
                amount=t.amount, balance_after=t.balance_after, reason=t.reason,
                label=_reason_label(t.reason), description=t.description, created_at=t.created_at,
            )
            for t in txs
        ],
    )  # fmt: skip


@router.get("/shop", response_model=list[ShopItemOut])
async def list_shop(current: CurrentUserDep, session: SessionDep) -> list[ShopItemOut]:
    owned = await shop.owned(session, current.user.id)
    user = current.user
    return [
        ShopItemOut(
            code=item.code, kind=item.kind.value, emoji=item.emoji, title=item.title,
            price=item.price, owned=item.code in owned,
            worn=(user.profile_frame if item.kind is ItemKind.FRAME else user.profile_badge)
            == item.code,
        )
        for item in SHOP_ITEMS
    ]  # fmt: skip


@router.post("/shop/{code}/buy", response_model=list[ShopItemOut])
async def buy_item(code: str, current: CurrentUserDep, session: SessionDep) -> list[ShopItemOut]:
    try:
        await shop.buy(session, current.user, code)
    except InsufficientCoinsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "insufficient coins") from exc
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown item") from exc
    return await list_shop(current, session)


@router.post("/shop/{code}/equip", response_model=list[ShopItemOut])
async def equip_item(code: str, current: CurrentUserDep, session: SessionDep) -> list[ShopItemOut]:
    try:
        await shop.toggle_equip(session, current.user, code)
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not owned") from exc
    return await list_shop(current, session)


@router.patch("/me/settings", status_code=status.HTTP_204_NO_CONTENT)
async def update_settings(body: SettingsIn, current: CurrentUserDep, session: SessionDep) -> None:
    user = current.user
    try:
        if body.display_name is not None:
            await users.set_display_name(session, user, body.display_name)
        if body.reminder_time is not None:
            if body.reminder_time == "off":
                user.reminder_time = None
            else:
                hours, minutes = body.reminder_time.split(":")
                user.reminder_time = time(int(hours), int(minutes))
                user.bot_blocked_at = None
        await users.set_privacy(
            session,
            user,
            profile_public=body.is_profile_public,
            show_in_leaderboard=body.show_in_leaderboard,
        )
    except InvalidInputError as exc:
        raise _unprocessable(str(exc)) from exc
