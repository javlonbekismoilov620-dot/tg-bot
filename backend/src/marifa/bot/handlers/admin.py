"""Admin buyruqlari. RBAC: faqat `admin` va undan yuqori rollar.

Ruxsati yo‘q foydalanuvchi uchun /admin oddiy noma’lum buyruq kabi ko‘rinadi —
admin panel mavjudligi oshkor qilinmaydi.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import AdminCb
from marifa.bot.filters.access import RoleFilter
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.core.enums import UserRole
from marifa.core.timeutils import utcnow
from marifa.services.stats import platform_stats

router = Router(name="admin")
router.message.filter(RoleFilter(UserRole.ADMIN))
router.callback_query.filter(RoleFilter(UserRole.ADMIN))


async def _show(event: Message | CallbackQuery, session: AsyncSession, settings: Settings) -> None:
    stats = await platform_stats(session, settings.tz)
    await ui.render(event, screens.admin_panel(stats, utcnow(), settings.tz))


@router.message(Command("admin"))
async def cmd_admin(
    message: Message, state: FSMContext, session: AsyncSession, settings: Settings
) -> None:
    await state.clear()
    await _show(message, session, settings)


@router.callback_query(AdminCb.filter(F.act == "refresh"))
async def on_refresh(callback: CallbackQuery, session: AsyncSession, settings: Settings) -> None:
    await _show(callback, session, settings)
