from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.db.models import User
from marifa.services import goals, users

router = Router(name="profile")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


async def _show(
    event: Message | CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    full = await users.load_with_favorites(session, user.id)
    goal = await goals.get_active_goal(session, user.id)
    await ui.render(event, screens.profile(full, goal, full.favorite_categories, settings.tz))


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
