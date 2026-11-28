from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.common import main_goal_progress
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.achievements import ACHIEVEMENTS
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import achievements, reading_stats, users

router = Router(name="profile")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


async def _show(
    event: Message | CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    full = await users.load_with_favorites(session, user.id)
    progress = await main_goal_progress(session, user, settings)
    totals = await reading_stats.totals(session, user.id, settings.tz)
    today = local_today(settings.tz)
    streak = await reading_stats.streak(session, user.id, today)
    unlocked = await achievements.unlocked(session, user.id)
    screen = screens.profile(
        full,
        progress,
        full.favorite_categories,
        settings.tz,
        totals=totals,
        streak=streak.current,
        achievements=(len(unlocked), len(ACHIEVEMENTS)),
    )
    await ui.render(event, screen)


@router.message(Command("profile"))
async def cmd_profile(
    message: Message, state: FSMContext, user: User, session: AsyncSession, settings: Settings
) -> None:
    await state.clear()
    await _show(message, user, session, settings)


@router.callback_query(NavCb.filter(F.to == Section.PROFILE))
async def on_profile(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    await _show(callback, user, session, settings)
