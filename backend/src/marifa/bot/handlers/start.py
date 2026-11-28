"""/start, /help, /cancel — har qanday holatda ishlaydigan buyruqlar."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.handlers.common import show_main_menu
from marifa.bot.keyboards.common import home_only
from marifa.bot.views import screens
from marifa.bot.views.format import e
from marifa.config import Settings
from marifa.db.models import User
from marifa.services import referral

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    user_created: bool = False,
) -> None:
    await state.clear()
    if user_created and command.args:
        # Taklif havolasi: t.me/<bot>?start=ref_KOD — faqat yangi foydalanuvchi uchun.
        await referral.attach(session, user, command.args)
    if user.is_onboarded:
        await show_main_menu(message, user, session, settings)
        return
    await ui.render(message, screens.welcome(user.name))


@router.message(Command("help"))
async def cmd_help(message: Message, settings: Settings) -> None:
    text = texts.HELP
    if settings.support_username:
        text += texts.HELP_SUPPORT.format(support=e(settings.support_username.lstrip("@")))
    await ui.render(message, screens.Screen(text, home_only()))


@router.message(Command("cancel"))
async def cmd_cancel(
    message: Message, state: FSMContext, user: User, session: AsyncSession, settings: Settings
) -> None:
    had_state = await state.get_state() is not None
    await state.clear()
    await message.answer(texts.CANCELLED if had_state else texts.NOTHING_TO_CANCEL)
    if user.is_onboarded:
        await show_main_menu(message, user, session, settings)
    else:
        await ui.render(message, screens.not_onboarded())
