"""Bir nechta router ishlatadigan ekran-ko‘rsatish funksiyalari."""

from __future__ import annotations

from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.timeutils import local_today, utcnow
from marifa.db.models import User
from marifa.services import goals, reading_stats
from marifa.services.reading_stats import GoalProgress


async def main_goal_progress(
    session: AsyncSession, user: User, settings: Settings
) -> GoalProgress | None:
    goal = await goals.get_active_goal(session, user.id)
    if goal is None:
        return None
    return await reading_stats.goal_progress(session, goal, local_today(settings.tz), settings.tz)


async def show_main_menu(
    event: Message | CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    progress = await main_goal_progress(session, user, settings)
    await ui.render(event, screens.main_menu(user, progress, utcnow(), settings.tz))
