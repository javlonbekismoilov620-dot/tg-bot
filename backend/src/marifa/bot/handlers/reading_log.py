"""📖 O‘qishni qayd etish: kitob → sahifalar → vaqt."""

from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import BookCb, LogCb, StatsCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.library import show_book
from marifa.bot.handlers.shelf import reward_notices
from marifa.bot.handlers.stats import show_stats
from marifa.bot.nav import Origin
from marifa.bot.states import LogSG
from marifa.bot.views import library as library_views
from marifa.bot.views import reading as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.core.validation import parse_positive_int
from marifa.db.models import User
from marifa.db.models.reading import MAX_MINUTES_PER_LOG, MAX_PAGES_PER_LOG
from marifa.services import catalog, shelf
from marifa.services.exceptions import InvalidInputError

router = Router(name="reading_log")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


@router.callback_query(LogCb.filter(F.a == "pick"))
async def on_pick(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await ui.render(callback, views.log_pick_book(await shelf.reading_now(session, user.id)))


@router.callback_query(LogCb.filter(F.a == "start"))
async def on_start(
    callback: CallbackQuery, callback_data: LogCb, state: FSMContext, session: AsyncSession
) -> None:
    title = texts.LOG_OTHER_TITLE
    back = StatsCb()
    if callback_data.b:
        book = await catalog.get_book(session, callback_data.b)
        if book is None:
            await ui.render(callback, library_views.not_found(texts.BOOK_NOT_FOUND))
            return
        title = book.title
        back = BookCb(id=book.id, o=callback_data.o)
    await state.set_state(LogSG.pages)
    message = await ui.render(callback, views.log_ask_pages(title, back))
    await state.set_data(
        {
            "book_id": callback_data.b or None,
            "origin": callback_data.o,
            "screen_id": message.message_id if message else None,
        }
    )


async def _ask_minutes(event: CallbackQuery | Message, state: FSMContext, pages: int) -> None:
    await state.update_data(pages=pages)
    await state.set_state(LogSG.minutes)
    await ui.render(event, views.log_ask_minutes(pages))


@router.callback_query(LogSG.pages, LogCb.filter(F.a == "pg"))
async def on_pages_button(callback: CallbackQuery, callback_data: LogCb, state: FSMContext) -> None:
    pages = parse_positive_int(callback_data.v)
    if pages is None or pages > MAX_PAGES_PER_LOG:
        return
    await _ask_minutes(callback, state, pages)


@router.message(LogSG.pages, F.text, ~F.text.startswith("/"))
async def on_pages_text(message: Message, state: FSMContext, bot: Bot) -> None:
    pages = parse_positive_int(message.text or "")
    if pages is None or pages > MAX_PAGES_PER_LOG:
        await message.answer(texts.LOG_PAGES_INVALID.format(max=MAX_PAGES_PER_LOG))
        return
    await ui.strip_keyboard(bot, message.chat.id, (await state.get_data()).get("screen_id"))
    await _ask_minutes(message, state, pages)


@router.callback_query(LogSG.minutes, LogCb.filter(F.a == "min"))
async def on_minutes(
    callback: CallbackQuery,
    callback_data: LogCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    data = await state.get_data()
    minutes = int(callback_data.v) if callback_data.v.isdigit() else 0
    today = local_today(settings.tz)
    try:
        change = await shelf.log_reading(
            session,
            user_id=user.id,
            book_id=data.get("book_id"),
            pages=int(data["pages"]),
            minutes=min(minutes, MAX_MINUTES_PER_LOG),
            today=today,
        )
    except (KeyError, InvalidInputError):
        await state.clear()
        callback_answer.text = texts.STALE_BUTTON
        return
    await state.clear()
    notice = views.log_saved_notice(
        int(data["pages"]), minutes, await shelf.pages_on(session, user.id, today)
    )
    if extra := await reward_notices(session, user, change.events, settings):
        notice += f"\n{extra}"
    if data.get("book_id"):
        await show_book(
            callback, user=user, session=session, settings=settings, book_id=int(data["book_id"]),
            origin=Origin.decode(data.get("origin", "")), notice=notice,
        )  # fmt: skip
    else:
        await show_stats(callback, user=user, session=session, settings=settings, notice=notice)


@router.callback_query(LogCb.filter())
async def on_stale(
    callback: CallbackQuery, state: FSMContext, callback_answer: CallbackAnswer
) -> None:
    """Holatga mos kelmagan qayd tugmasi (masalan, eski xabar)."""
    await state.clear()
    callback_answer.text = texts.STALE_BUTTON
