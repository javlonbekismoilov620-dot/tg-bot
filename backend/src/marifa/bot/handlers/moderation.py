"""🛡 Moderatsiya — faqat `moderator` va undan yuqori rollar."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import ModCb
from marifa.bot.filters.access import RoleFilter
from marifa.bot.views import community as views
from marifa.core.enums import UserRole
from marifa.db.models import User
from marifa.services import reviews
from marifa.services.exceptions import InvalidInputError

router = Router(name="moderation")
router.message.filter(RoleFilter(UserRole.MODERATOR))
router.callback_query.filter(RoleFilter(UserRole.MODERATOR))


async def _show(event: Message | CallbackQuery, session: AsyncSession) -> None:
    queue = await reviews.moderation_queue(session, limit=1)
    count = await reviews.open_reports_count(session)
    await ui.render(event, views.moderation_screen(queue[0] if queue else None, count))


@router.message(Command("moderation"))
async def cmd_moderation(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    await _show(message, session)


@router.callback_query(ModCb.filter(F.a.in_({"keep", "hide", "ban"})))
async def on_decision(
    callback: CallbackQuery,
    callback_data: ModCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await reviews.moderate(
            session, moderator=user, review_id=callback_data.id, decision=callback_data.a
        )
    except InvalidInputError:
        callback_answer.text = texts.STALE_BUTTON
    else:
        callback_answer.text = texts.MODERATED
    await _show(callback, session)
