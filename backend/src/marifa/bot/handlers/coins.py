from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import CoinCb, NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.db.models import User
from marifa.services import coins

router = Router(name="coins")
router.callback_query.filter(OnboardedFilter())

HISTORY_LIMIT = 10


@router.callback_query(NavCb.filter(F.to == Section.COINS))
async def on_coins(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await state.clear()
    await ui.render(callback, screens.coins(user))


@router.callback_query(CoinCb.filter(F.act == "history"))
async def on_history(
    callback: CallbackQuery, user: User, session: AsyncSession, settings: Settings
) -> None:
    transactions = await coins.recent_transactions(session, user.id, limit=HISTORY_LIMIT)
    await ui.render(callback, screens.coins_history(transactions, settings.tz, HISTORY_LIMIT))


@router.callback_query(CoinCb.filter(F.act == "rules"))
async def on_rules(callback: CallbackQuery) -> None:
    await ui.render(callback, screens.coins_rules())
