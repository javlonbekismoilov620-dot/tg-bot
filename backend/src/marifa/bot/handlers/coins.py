from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import CoinCb, NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import gamification as gamification_views
from marifa.bot.views import screens
from marifa.config import Settings
from marifa.db.models import User
from marifa.services import coins, shop
from marifa.services.exceptions import InsufficientCoinsError, InvalidInputError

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


# ───────────────────────────── Do‘kon ─────────────────────────────


@router.callback_query(CoinCb.filter(F.act == "shop"))
async def on_shop(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    await ui.render(
        callback, gamification_views.shop_screen(user, await shop.owned(session, user.id))
    )


@router.callback_query(CoinCb.filter(F.act == "buy"))
async def on_buy(
    callback: CallbackQuery,
    callback_data: CoinCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        item = shop.get_item(callback_data.v)
    except InvalidInputError:
        return
    if item.code in await shop.owned(session, user.id):
        callback_answer.text = texts.SHOP_ALREADY
        return
    if user.coin_balance < item.price:
        callback_answer.text = texts.SHOP_NOT_ENOUGH
        callback_answer.show_alert = True
        return
    await ui.render(callback, gamification_views.shop_confirm(item, user.coin_balance))


@router.callback_query(CoinCb.filter(F.act == "buy_ok"))
async def on_buy_confirm(
    callback: CallbackQuery,
    callback_data: CoinCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        bought = await shop.buy(session, user, callback_data.v)
    except InsufficientCoinsError:
        callback_answer.text = texts.SHOP_NOT_ENOUGH
        callback_answer.show_alert = True
    except InvalidInputError:
        return
    else:
        callback_answer.text = texts.SHOP_BOUGHT if bought else texts.SHOP_ALREADY
    await ui.render(
        callback, gamification_views.shop_screen(user, await shop.owned(session, user.id))
    )


@router.callback_query(CoinCb.filter(F.act == "wear"))
async def on_wear(
    callback: CallbackQuery,
    callback_data: CoinCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await shop.toggle_equip(session, user, callback_data.v)
    except InvalidInputError:
        return
    callback_answer.text = texts.SAVED
    await ui.render(
        callback, gamification_views.shop_screen(user, await shop.owned(session, user.id))
    )
