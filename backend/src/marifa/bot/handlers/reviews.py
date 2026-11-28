"""💬 Kitoblarga ommaviy sharhlar."""

from __future__ import annotations

from datetime import datetime, time

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import RevCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.shelf import reward_notices
from marifa.bot.nav import Origin
from marifa.bot.states import ReviewSG
from marifa.bot.views import community as views
from marifa.bot.views import library as library_views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import catalog, reviews
from marifa.services.exceptions import InvalidInputError
from marifa.services.reviews import ReviewRejected

router = Router(name="reviews")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())


def _is(action: str):  # type: ignore[no-untyped-def]
    return RevCb.filter(F.a == action)


async def show_reviews(
    event: CallbackQuery | Message,
    *,
    user: User,
    session: AsyncSession,
    book_id: int,
    page: int,
    origin: str,
    notice: str | None = None,
) -> None:
    book = await catalog.get_book(session, book_id)
    if book is None:
        await ui.render(event, library_views.not_found(texts.BOOK_NOT_FOUND))
        return
    items = await reviews.list_for_book(session, book.id, user.id, page=page)
    own = await reviews.get_own(session, user.id, book.id)
    screen = views.reviews_screen(book, items, own, user, Origin.decode(origin))
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


@router.callback_query(_is("list"))
async def on_list(
    callback: CallbackQuery,
    callback_data: RevCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    await state.clear()
    await show_reviews(
        callback, user=user, session=session, book_id=callback_data.b, page=callback_data.p,
        origin=callback_data.o,
    )  # fmt: skip


@router.callback_query(_is("write"))
async def on_write(
    callback: CallbackQuery,
    callback_data: RevCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    book = await catalog.get_book(session, callback_data.b)
    if book is None:
        await ui.render(callback, library_views.not_found(texts.BOOK_NOT_FOUND))
        return
    own = await reviews.get_own(session, user.id, book.id)
    await state.set_state(ReviewSG.text)
    message = await ui.render(
        callback, views.review_prompt(book, own, Origin.decode(callback_data.o))
    )
    await state.update_data(
        book_id=book.id, origin=callback_data.o, screen_id=message.message_id if message else None
    )


@router.message(ReviewSG.text, F.text, ~F.text.startswith("/"))
async def on_text(
    message: Message,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    bot: Bot,
) -> None:
    data = await state.get_data()
    today = local_today(settings.tz)
    try:
        review, events = await reviews.publish(
            session,
            user=user,
            book_id=int(data["book_id"]),
            text=message.text or "",
            today=today,
            day_start=datetime.combine(today, time.min, tzinfo=settings.tz),
        )
    except ReviewRejected as exc:
        template = texts.REVIEW_REJECTED.get(exc.reason, texts.ERROR_GENERIC)
        await message.answer(template.format(min=reviews.MIN_LENGTH, max=reviews.MAX_LENGTH))
        return
    except KeyError:
        await state.clear()
        return
    await state.clear()
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    notice = texts.REVIEW_PUBLISHED if events else texts.REVIEW_UPDATED
    if extra := await reward_notices(session, user, events, settings):
        notice += f"\n{extra}"
    await show_reviews(
        message, user=user, session=session, book_id=review.book_id, page=0,
        origin=data.get("origin", ""), notice=notice,
    )  # fmt: skip


@router.callback_query(_is("del"))
async def on_delete(
    callback: CallbackQuery,
    callback_data: RevCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    await reviews.remove_own(session, user.id, callback_data.b)
    callback_answer.text = texts.REVIEW_DELETED
    await show_reviews(
        callback,
        user=user,
        session=session,
        book_id=callback_data.b,
        page=0,
        origin=callback_data.o,
    )


@router.callback_query(_is("vote"))
async def on_vote(
    callback: CallbackQuery,
    callback_data: RevCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        _, events = await reviews.toggle_helpful(
            session, review_id=callback_data.id, voter_id=user.id
        )
    except InvalidInputError:
        callback_answer.text = texts.REVIEW_OWN_VOTE
        return
    await reward_notices(session, user, events, settings)
    await show_reviews(
        callback, user=user, session=session, book_id=callback_data.b, page=callback_data.p,
        origin=callback_data.o,
    )  # fmt: skip


@router.callback_query(_is("rep"))
async def on_report(callback: CallbackQuery, callback_data: RevCb) -> None:
    await ui.render(
        callback,
        views.report_prompt(callback_data.id, callback_data.b, callback_data.p, callback_data.o),
    )


@router.callback_query(_is("repr"))
async def on_report_reason(
    callback: CallbackQuery,
    callback_data: RevCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        created = await reviews.report(
            session, review_id=callback_data.id, reporter_id=user.id, reason=callback_data.v
        )
    except InvalidInputError:
        callback_answer.text = texts.STALE_BUTTON
        return
    callback_answer.text = texts.REPORT_SENT if created else texts.REPORT_DUPLICATE
    await show_reviews(
        callback, user=user, session=session, book_id=callback_data.b, page=callback_data.p,
        origin=callback_data.o,
    )  # fmt: skip
