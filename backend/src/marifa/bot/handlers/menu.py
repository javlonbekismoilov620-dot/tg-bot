"""Bosh menyu va hali ishga tushmagan bo‘limlar."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.common import show_main_menu
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.db.models import User

router = Router(name="menu")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())

#: Keyingi sprintlarda ishga tushadigan bo‘limlar. Bo‘lim tayyor bo‘lgach shu ro‘yxatdan
#: olib tashlanadi va o‘z routeri ulanadi.
UPCOMING_SECTIONS = frozenset(
    {
        Section.LIBRARY,
        Section.SEARCH,
        Section.RECOMMEND,
        Section.GOALS,
        Section.ACHIEVEMENTS,
        Section.STATS,
        Section.READERS,
    }
)


@router.message(Command("menu"))
async def cmd_menu(
    message: Message, state: FSMContext, user: User, session: AsyncSession, settings: Settings
) -> None:
    await state.clear()
    await show_main_menu(message, user, session, settings)


@router.callback_query(NavCb.filter(F.to == Section.HOME))
async def on_home(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    await show_main_menu(callback, user, session, settings)


@router.callback_query(NavCb.filter(F.to.in_(UPCOMING_SECTIONS)))
async def on_upcoming(callback: CallbackQuery, callback_data: NavCb, state: FSMContext) -> None:
    await state.clear()
    await ui.render(callback, screens.upcoming(callback_data.to))
