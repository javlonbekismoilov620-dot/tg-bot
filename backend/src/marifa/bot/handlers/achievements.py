"""🏆 Yutuqlar."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import gamification as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import achievements

router = Router(name="achievements")
router.callback_query.filter(OnboardedFilter())


@router.callback_query(NavCb.filter(F.to == Section.ACHIEVEMENTS))
async def on_achievements(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    states = await achievements.overview(session, user.id, local_today(settings.tz))
    await ui.render(callback, views.achievements_screen(states, settings.tz))
