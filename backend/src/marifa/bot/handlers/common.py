"""Bir nechta router ishlatadigan ekran-ko‘rsatish funksiyalari."""

from __future__ import annotations

from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.timeutils import utcnow
from marifa.db.models import User
from marifa.services import goals


async def show_main_menu(
    event: Message | CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    goal = await goals.get_active_goal(session, user.id)
    await ui.render(event, screens.main_menu(user, goal, utcnow(), settings.tz))
