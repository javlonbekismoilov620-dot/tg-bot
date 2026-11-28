"""🗂 Shaxsiy javon: holat, sevimlilar, baho, shaxsiy qayd, javon bo‘limlari."""

from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import LibCb, ShelfCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.library import show_book
from marifa.bot.nav import Origin
from marifa.bot.states import ShelfSG
from marifa.bot.views import library as library_views
from marifa.bot.views import reading as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import Book, ShelfStatus, User
from marifa.db.models.reading import MAX_NOTE_LENGTH
from marifa.services import catalog, rewards, shelf
from marifa.services.events import Event
from marifa.services.exceptions import InvalidInputError
from marifa.services.shelf import SECTIONS

router = Router(name="shelf")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


def _is(action: str):  # type: ignore[no-untyped-def]
    return ShelfCb.filter(F.a == action)


async def _book_or_404(callback: CallbackQuery, session: AsyncSession, book_id: int) -> Book | None:
    book = await catalog.get_book(session, book_id)
    if book is None:
        await ui.render(callback, library_views.not_found(texts.BOOK_NOT_FOUND))
    return book


async def reward_notices(
    session: AsyncSession, user: User, events: list[Event], settings: Settings
) -> str | None:
    outcome = await rewards.process(
        session, user, events, today=local_today(settings.tz), tz=settings.tz
    )
    return "\n".join(outcome.notices) or None


# ───────────────────────────── Javon sahifalari ─────────────────────────────


@router.callback_query(LibCb.filter(F.v == "shelf"))
async def on_shelf_home(
    callback: CallbackQuery, state: FSMContext, user: User, session: AsyncSession
) -> None:
    await state.clear()
    await ui.render(callback, views.shelf_home(await shelf.section_counts(session, user.id)))


@router.callback_query(LibCb.filter(F.v == "sh"))
async def on_shelf_section(
    callback: CallbackQuery, callback_data: LibCb, user: User, session: AsyncSession
) -> None:
    if not 0 <= callback_data.id < len(SECTIONS):
        await ui.render(callback, views.shelf_home(await shelf.section_counts(session, user.id)))
        return
    section = SECTIONS[callback_data.id]
    page = await shelf.list_section(session, user.id, section, page=callback_data.p)
    await ui.render(callback, views.shelf_section(section, page))


# ───────────────────────────── Holat va sevimlilar ─────────────────────────────


@router.callback_query(_is("st"))
async def on_pick_status(
    callback: CallbackQuery, callback_data: ShelfCb, user: User, session: AsyncSession
) -> None:
    if (book := await _book_or_404(callback, session, callback_data.b)) is None:
        return
    entry = await shelf.get_entry(session, user.id, book.id)
    await ui.render(callback, views.pick_status(book, entry, Origin.decode(callback_data.o)))


@router.callback_query(_is("set"))
async def on_set_status(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        status = ShelfStatus(callback_data.v)
        change = await shelf.set_status(
            session, user_id=user.id, book_id=callback_data.b, status=status
        )
    except (ValueError, InvalidInputError):
        callback_answer.text = texts.BOOK_NOT_FOUND
        return
    notice = await reward_notices(session, user, change.events, settings)
    origin = Origin.decode(callback_data.o)
    if change.events and (book := await catalog.get_book(session, callback_data.b)) is not None:
        # Kitob endi tugatildi — baholashni taklif qilamiz.
        screen = views.rate_prompt(book, origin, just_finished=True)
        await ui.render(callback, ui.with_notice(screen, notice) if notice else screen)
        return
    callback_answer.text = texts.SAVED
    await show_book(
        callback, user=user, session=session, settings=settings, book_id=callback_data.b,
        origin=origin, notice=notice,
    )  # fmt: skip


@router.callback_query(_is("fav"))
async def on_toggle_favorite(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await shelf.toggle_favorite(session, user_id=user.id, book_id=callback_data.b)
    except InvalidInputError:
        callback_answer.text = texts.BOOK_NOT_FOUND
        return
    callback_answer.text = texts.SAVED
    await show_book(
        callback, user=user, session=session, settings=settings, book_id=callback_data.b,
        origin=Origin.decode(callback_data.o),
    )  # fmt: skip


# ───────────────────────────── Baholash ─────────────────────────────


@router.callback_query(_is("rate"))
async def on_rate_prompt(
    callback: CallbackQuery, callback_data: ShelfCb, session: AsyncSession
) -> None:
    if (book := await _book_or_404(callback, session, callback_data.b)) is None:
        return
    await ui.render(
        callback, views.rate_prompt(book, Origin.decode(callback_data.o), just_finished=False)
    )


@router.callback_query(_is("r"))
async def on_rate(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await shelf.rate(
            session, user_id=user.id, book_id=callback_data.b, rating=int(callback_data.v)
        )
    except (ValueError, InvalidInputError):
        callback_answer.text = texts.STALE_BUTTON
        return
    callback_answer.text = texts.RATED
    await show_book(
        callback, user=user, session=session, settings=settings, book_id=callback_data.b,
        origin=Origin.decode(callback_data.o),
    )  # fmt: skip


# ───────────────────────────── Shaxsiy qayd ─────────────────────────────


@router.callback_query(_is("note"))
async def on_note_prompt(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    if (book := await _book_or_404(callback, session, callback_data.b)) is None:
        return
    entry = await shelf.get_entry(session, user.id, book.id)
    await state.set_state(ShelfSG.note)
    message = await ui.render(
        callback, views.note_prompt(book, entry, Origin.decode(callback_data.o))
    )
    await state.update_data(
        book_id=book.id, origin=callback_data.o, screen_id=message.message_id if message else None
    )


@router.message(ShelfSG.note, F.text, ~F.text.startswith("/"))
async def on_note_text(
    message: Message,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    bot: Bot,
) -> None:
    data = await state.get_data()
    try:
        change = await shelf.set_note(
            session,
            user_id=user.id,
            book_id=int(data["book_id"]),
            note=message.text or "",
            today=local_today(settings.tz),
        )
    except InvalidInputError:
        await message.answer(texts.NOTE_INVALID.format(max=MAX_NOTE_LENGTH))
        return
    except KeyError:
        await state.clear()
        return
    await state.clear()
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    extra = await reward_notices(session, user, change.events, settings)
    notice = texts.NOTE_SAVED + (f"\n{extra}" if extra else "")
    await show_book(
        message, user=user, session=session, settings=settings, book_id=int(data["book_id"]),
        origin=Origin.decode(data.get("origin", "")), notice=notice,
    )  # fmt: skip


# ───────────────────────────── Olib tashlash ─────────────────────────────


@router.callback_query(_is("rm"))
async def on_remove(callback: CallbackQuery, callback_data: ShelfCb, session: AsyncSession) -> None:
    if (book := await _book_or_404(callback, session, callback_data.b)) is None:
        return
    await ui.render(callback, views.remove_confirm(book, Origin.decode(callback_data.o)))


@router.callback_query(_is("rmok"))
async def on_remove_confirm(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    await shelf.remove(session, user_id=user.id, book_id=callback_data.b)
    callback_answer.text = texts.REMOVED
    await show_book(
        callback, user=user, session=session, settings=settings, book_id=callback_data.b,
        origin=Origin.decode(callback_data.o),
    )  # fmt: skip


@router.callback_query(_is("back"))
async def on_back_to_book(
    callback: CallbackQuery,
    callback_data: ShelfCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await show_book(
        callback, user=user, session=session, settings=settings, book_id=callback_data.b,
        origin=Origin.decode(callback_data.o),
    )  # fmt: skip
