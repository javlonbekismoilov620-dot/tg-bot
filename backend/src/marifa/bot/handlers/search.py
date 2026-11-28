"""🔍 Kitob izlash. Ro‘yxatdan o‘tgan foydalanuvchi istalgan matnni yozsa — bu qidiruv so‘rovi."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import NavCb, SearchCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import library as views
from marifa.core.text_search import normalize
from marifa.db.models import User
from marifa.logging import get_logger
from marifa.services import catalog

router = Router(name="search")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())
log = get_logger(__name__)


@router.callback_query(NavCb.filter(F.to == Section.SEARCH))
async def on_search(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await ui.render(callback, views.search_prompt())


@router.callback_query(SearchCb.filter())
async def on_search_page(
    callback: CallbackQuery, callback_data: SearchCb, user: User, session: AsyncSession
) -> None:
    entry = await catalog.get_search(session, callback_data.id, user.id)
    if entry is None:
        await ui.render(callback, ui.with_notice(views.search_prompt(), texts.SEARCH_EXPIRED))
        return
    page = await catalog.search_books(session, entry.query, page=callback_data.p)
    authors = await catalog.search_authors(session, entry.query)
    await ui.render(callback, views.search_results(entry.query, entry.id, page, authors))


@router.message(StateFilter(None), F.text, ~F.text.startswith("/"))
async def on_text_query(message: Message, user: User, session: AsyncSession) -> None:
    query = " ".join((message.text or "").split())[: catalog.SEARCH_MAX_LENGTH]
    if len(normalize(query)) < catalog.SEARCH_MIN_LENGTH:
        await message.answer(texts.SEARCH_TOO_SHORT)
        return

    page = await catalog.search_books(session, query)
    authors = await catalog.search_authors(session, query)
    entry = await catalog.log_search(session, user_id=user.id, query=query, results=page.total)
    log.info("search", results=page.total, authors=len(authors))
    await ui.render(message, views.search_results(query, entry.id, page, authors))
