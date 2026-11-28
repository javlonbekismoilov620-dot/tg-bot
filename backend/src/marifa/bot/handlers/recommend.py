"""🧠 Menga kitob tavsiya qil: 5 savol → AI (yoki qoidaviy) tavsiyalar, kun kitobi."""

from __future__ import annotations

from collections.abc import Sequence

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import NavCb, RecCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.handlers.library import show_book
from marifa.bot.nav import Origin, OriginKind
from marifa.bot.states import RecommendSG
from marifa.bot.views import recommend as views
from marifa.config import Settings
from marifa.core.text_search import normalize
from marifa.core.timeutils import local_today, utcnow
from marifa.db.models import User
from marifa.services import recommender, users
from marifa.services.recommender import Answers, Recommender

router = Router(name="recommend")
router.message.filter(OnboardedFilter())
router.callback_query.filter(OnboardedFilter())

TOPIC_MIN_LENGTH = 2
TOPIC_MAX_LENGTH = 60


def _ai(settings: Settings, ai_recommender: Recommender | None) -> Recommender | None:
    """Dispatcher’ga berilgan provayder (testlarda — soxta), aks holda sozlamalardagi."""
    return ai_recommender if ai_recommender is not None else recommender.ai_provider(settings)


async def _show_home(
    event: CallbackQuery | Message,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    ai_recommender: Recommender | None,
    notice: str | None = None,
) -> None:
    last = await recommender.last_request(session, user.id)
    screen = views.home(
        ai_enabled=_ai(settings, ai_recommender) is not None,
        last_request_id=last.id if last else None,
    )
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


async def _show_question(
    event: CallbackQuery | Message, *, session: AsyncSession, user: User, progress: views.Progress
) -> None:
    categories: Sequence = ()
    favorites: Sequence[int] = ()
    if progress.step == 2:
        categories = await users.list_active_categories(session)
        favorites = await users.favorite_category_ids(session, user.id)
    await ui.render(event, views.question(progress, categories, favorites))


async def _run(
    callback: CallbackQuery,
    callback_answer: CallbackAnswer,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    answers: Answers,
    ai_recommender: Recommender | None,
    exclude: Sequence[int] = (),
) -> None:
    # AI javobi bir necha soniya olishi mumkin: tugmani darhol “bo‘shatamiz” va kutish ekranini
    # ko‘rsatamiz (aks holda Telegram callback’ga javob muddati o‘tib ketadi).
    callback_answer.disable()
    await callback.answer()
    await ui.render(callback, views.loading())
    result = await recommender.recommend(
        session,
        user,
        answers,
        settings=settings,
        today=local_today(settings.tz),
        provider=_ai(settings, ai_recommender),
        exclude=exclude,
    )
    await ui.render(callback, views.results(result))


@router.callback_query(NavCb.filter(F.to == Section.RECOMMEND))
@router.callback_query(RecCb.filter(F.a == "home"))
async def on_home(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    ai_recommender: Recommender | None = None,
) -> None:
    await state.clear()
    await _show_home(
        callback, user=user, session=session, settings=settings, ai_recommender=ai_recommender
    )


@router.callback_query(RecCb.filter(F.a == "q"))
async def on_question(
    callback: CallbackQuery,
    callback_data: RecCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
    ai_recommender: Recommender | None = None,
) -> None:
    progress = views.Progress.from_cb(callback_data)
    if not progress.complete:
        # Mavzu yozish oynasidan tugma bilan chiqilsa — matn kutish rejimi tugaydi.
        await state.set_state(None)
        await _show_question(callback, session=session, user=user, progress=progress)
        return
    data = await state.get_data()
    topic = data.get("rec_topic") if progress.own_topic else None
    await state.clear()
    await _run(
        callback,
        callback_answer,
        user=user,
        session=session,
        settings=settings,
        answers=progress.answers(topic if isinstance(topic, str) else None),
        ai_recommender=ai_recommender,
    )


@router.callback_query(RecCb.filter(F.a == "tx"))
async def on_own_topic(
    callback: CallbackQuery,
    callback_data: RecCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
) -> None:
    progress = views.Progress.from_cb(callback_data)
    if progress.step != 3:
        await _show_question(callback, session=session, user=user, progress=progress)
        return
    await state.set_state(RecommendSG.topic)
    message = await ui.render(callback, views.topic_prompt(progress))
    await state.update_data(
        rec_codes=progress.codes,
        rec_category=progress.category,
        screen_id=message.message_id if message else None,
    )


@router.message(RecommendSG.topic, F.text, ~F.text.startswith("/"))
async def on_topic_text(
    message: Message,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    bot: Bot,
    ai_recommender: Recommender | None = None,
) -> None:
    topic = " ".join((message.text or "").split())
    if not TOPIC_MIN_LENGTH <= len(topic) <= TOPIC_MAX_LENGTH or len(normalize(topic)) < 2:
        await message.answer(
            texts.REC_TOPIC_INVALID.format(min=TOPIC_MIN_LENGTH, max=TOPIC_MAX_LENGTH)
        )
        return
    data = await state.get_data()
    progress = views.Progress(str(data.get("rec_codes", "")), int(data.get("rec_category", -1)))
    if not progress.valid or progress.step != 3:
        await state.clear()
        await _show_home(
            message, user=user, session=session, settings=settings, ai_recommender=ai_recommender
        )
        return
    await state.set_state(None)
    await state.update_data(rec_topic=topic)
    await ui.strip_keyboard(bot, message.chat.id, data.get("screen_id"))
    await _show_question(
        message, session=session, user=user, progress=progress.add(views.OWN_TOPIC)
    )


@router.message(StateFilter(RecommendSG.topic), ~F.text.startswith("/"))
async def on_topic_other(message: Message) -> None:
    await message.answer(texts.REC_TOPIC_INVALID.format(min=TOPIC_MIN_LENGTH, max=TOPIC_MAX_LENGTH))


@router.callback_query(RecCb.filter(F.a == "show"))
async def on_show(
    callback: CallbackQuery,
    callback_data: RecCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    ai_recommender: Recommender | None = None,
) -> None:
    await state.clear()
    result = await recommender.load(session, callback_data.id, user.id)
    if result is None:
        await _show_home(
            callback, user=user, session=session, settings=settings,
            ai_recommender=ai_recommender, notice=texts.REC_NOT_FOUND,
        )  # fmt: skip
        return
    await ui.render(callback, views.results(result))


@router.callback_query(RecCb.filter(F.a == "more"))
async def on_more(
    callback: CallbackQuery,
    callback_data: RecCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
    ai_recommender: Recommender | None = None,
) -> None:
    await state.clear()
    previous = await recommender.load(session, callback_data.id, user.id)
    if previous is None:
        await _show_home(
            callback, user=user, session=session, settings=settings,
            ai_recommender=ai_recommender, notice=texts.REC_NOT_FOUND,
        )  # fmt: skip
        return
    answers = Answers.from_dict(previous.request.answers)
    since = utcnow() - recommender.REPEAT_WINDOW
    exclude = await recommender.recently_recommended(session, user.id, answers, since)
    await _run(
        callback,
        callback_answer,
        user=user,
        session=session,
        settings=settings,
        answers=answers,
        ai_recommender=ai_recommender,
        exclude=exclude,
    )


@router.callback_query(RecCb.filter(F.a == "daily"))
async def on_daily(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    await state.clear()
    book = await recommender.daily_pick(session, user, local_today(settings.tz))
    if book is None:
        callback_answer.text = texts.REC_DAILY_EMPTY
        return
    await show_book(
        callback,
        user=user,
        session=session,
        settings=settings,
        book_id=book.id,
        origin=Origin(OriginKind.REC, 0),
        notice=texts.REC_DAILY_NOTICE,
        record_view=True,
    )
