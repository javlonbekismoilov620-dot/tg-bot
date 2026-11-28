"""📚 Kutubxona: janrlar, to‘plamlar, mualliflar, kitob va muallif sahifalari."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import AuthorCb, BookCb, LibCb, NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.nav import Origin
from marifa.bot.views import library as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import catalog, reviews, rewards, shelf, users
from marifa.services.catalog import BookSort
from marifa.services.events import BookViewed

router = Router(name="library")
router.callback_query.filter(OnboardedFilter())

_SORTS = {
    "new": BookSort.NEW,
    "pop": BookSort.POPULAR,
    "trend": BookSort.TRENDING,
    "read": BookSort.MOST_READ,
    "rated": BookSort.TOP_RATED,
}


async def show_library(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    overview = await catalog.overview(session)
    categories = await users.list_active_categories(session)
    counts = await catalog.category_book_counts(session)
    favorites = set(await users.favorite_category_ids(session, user.id))
    await ui.render(callback, views.library_home(overview, categories, counts, favorites))


@router.callback_query(NavCb.filter(F.to == Section.LIBRARY))
async def on_library(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await show_library(callback, user, session)


@router.callback_query(LibCb.filter(F.v == "home"))
async def on_library_home(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    await show_library(callback, user, session)


@router.callback_query(LibCb.filter(F.v == "cat"))
async def on_category(callback: CallbackQuery, callback_data: LibCb, session: AsyncSession) -> None:
    category = await catalog.get_category(session, callback_data.id)
    if category is None:
        await ui.render(callback, views.not_found(texts.LIST_EMPTY_CATEGORY))
        return
    page = await catalog.list_category_books(session, category.id, page=callback_data.p)
    await ui.render(callback, views.category_list(category, page))


@router.callback_query(LibCb.filter(F.v.in_(_SORTS)))
async def on_collection(
    callback: CallbackQuery, callback_data: LibCb, session: AsyncSession, settings: Settings
) -> None:
    page = await catalog.list_books(
        session,
        sort=_SORTS[callback_data.v],
        today=local_today(settings.tz),
        page=callback_data.p,
    )
    await ui.render(callback, views.collection_list(callback_data.v, page))


@router.callback_query(LibCb.filter(F.v == "authors"))
async def on_authors(callback: CallbackQuery, callback_data: LibCb, session: AsyncSession) -> None:
    page = await catalog.list_authors(session, page=callback_data.p)
    await ui.render(callback, views.authors_list(page))


async def show_book(
    event: CallbackQuery | Message,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    book_id: int,
    origin: Origin,
    notice: str | None = None,
    record_view: bool = False,
) -> None:
    """Kitob kartochkasi (javon holati, baholar va qonuniy manbalar bilan)."""
    book = await catalog.get_book(session, book_id)
    if book is None:
        await ui.render(event, views.not_found(texts.BOOK_NOT_FOUND))
        return
    if record_view:
        today = local_today(settings.tz)
        if await catalog.record_view(session, user_id=user.id, book_id=book.id, today=today):
            outcome = await rewards.process(
                session, user, [BookViewed(user.id, book.id, today)], today=today, tz=settings.tz
            )
            if outcome.notices:
                notice = "\n".join(filter(None, (notice, *outcome.notices)))
    screen = views.book_card(
        book,
        viewers=await catalog.book_viewers(session, book.id),
        sources=catalog.active_sources(book),
        origin=origin,
        entry=await shelf.get_entry(session, user.id, book.id),
        readers=await shelf.book_reader_stats(session, book.id),
        reviews_count=await reviews.count_for_book(session, book.id),
    )
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


@router.callback_query(BookCb.filter())
async def on_book(
    callback: CallbackQuery,
    callback_data: BookCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    await show_book(
        callback,
        user=user,
        session=session,
        settings=settings,
        book_id=callback_data.id,
        origin=Origin.decode(callback_data.o),
        record_view=True,
    )


@router.callback_query(AuthorCb.filter())
async def on_author(
    callback: CallbackQuery, callback_data: AuthorCb, session: AsyncSession
) -> None:
    author = await catalog.get_author(session, callback_data.id)
    if author is None:
        await ui.render(callback, views.not_found(texts.AUTHOR_NOT_FOUND))
        return
    books = await catalog.author_books(session, author.id)
    await ui.render(callback, views.author_card(author, books, Origin.decode(callback_data.o)))
