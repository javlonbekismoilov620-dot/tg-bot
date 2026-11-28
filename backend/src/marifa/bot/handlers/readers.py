"""👥 Kitobxonlar: reytinglar, ommaviy profillar, klublar, marafonlar, taklif."""

from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.utils.callback_answer import CallbackAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import CommCb, NavCb, Section
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import community as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import Book, User
from marifa.services import clubs, leaderboard, readers, referral
from marifa.services.exceptions import InvalidInputError
from marifa.services.leaderboard import Metric
from marifa.services.reading_stats import period_for

router = Router(name="readers")
router.callback_query.filter(OnboardedFilter())

PERIODS = ("week", "month", "year")


def _is(action: str):  # type: ignore[no-untyped-def]
    return CommCb.filter(F.a == action)


@router.callback_query(NavCb.filter(F.to == Section.READERS))
@router.callback_query(_is("home"))
async def on_home(callback: CallbackQuery, state: FSMContext, user: User) -> None:
    await state.clear()
    await ui.render(callback, views.readers_home(user))


@router.callback_query(_is("lb"))
async def on_leaderboard(
    callback: CallbackQuery,
    callback_data: CommCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    try:
        metric = Metric(callback_data.v)
    except ValueError:
        metric = Metric.PAGES
    period_key = callback_data.p if callback_data.p in PERIODS else "week"
    period = period_for(period_key, local_today(settings.tz))
    rows = await leaderboard.top(session, metric, period, settings.tz)
    me = await leaderboard.position(session, user.id, metric, period, settings.tz)
    await ui.render(callback, views.leaderboard(metric, period_key, rows, me, user))


@router.callback_query(_is("user"))
async def on_user(
    callback: CallbackQuery, callback_data: CommCb, session: AsyncSession, settings: Settings
) -> None:
    profile = await readers.public_profile(session, callback_data.id, settings.tz)
    back = CommCb(a="lb", v=callback_data.v or "pages", p=callback_data.p or "week")
    await ui.render(callback, views.public_profile(profile, back))


# ───────────────────────────── Klublar ─────────────────────────────


@router.callback_query(_is("clubs"))
async def on_clubs(callback: CallbackQuery, session: AsyncSession) -> None:
    await ui.render(callback, views.clubs_screen(await clubs.list_clubs(session)))


async def _show_club(
    callback: CallbackQuery, session: AsyncSession, club_id: int, user: User
) -> None:
    club = await clubs.get_club(session, club_id)
    if club is None:
        await ui.render(callback, views.clubs_screen(await clubs.list_clubs(session)))
        return
    book = await session.get(Book, club.current_book_id) if club.current_book_id else None
    await ui.render(
        callback,
        views.club_card(
            club,
            await clubs.members_count(session, club.id),
            book,
            await clubs.is_member(session, club.id, user.id),
        ),
    )


@router.callback_query(_is("club"))
async def on_club(
    callback: CallbackQuery, callback_data: CommCb, user: User, session: AsyncSession
) -> None:
    await _show_club(callback, session, callback_data.id, user)


@router.callback_query(_is("club_join"))
async def on_club_join(
    callback: CallbackQuery,
    callback_data: CommCb,
    user: User,
    session: AsyncSession,
    callback_answer: CallbackAnswer,
) -> None:
    try:
        await clubs.toggle_membership(session, callback_data.id, user.id)
    except InvalidInputError:
        callback_answer.text = texts.STALE_BUTTON
    else:
        callback_answer.text = texts.SAVED
    await _show_club(callback, session, callback_data.id, user)


# ───────────────────────────── Marafonlar ─────────────────────────────


@router.callback_query(_is("marathons"))
async def on_marathons(callback: CallbackQuery, session: AsyncSession, settings: Settings) -> None:
    items = await clubs.list_marathons(session, local_today(settings.tz))
    await ui.render(callback, views.marathons_screen(items))


async def _show_marathon(
    callback: CallbackQuery, session: AsyncSession, settings: Settings, marathon_id: int, user: User
) -> None:
    today = local_today(settings.tz)
    marathon = await clubs.get_marathon(session, marathon_id)
    if marathon is None:
        await ui.render(
            callback, views.marathons_screen(await clubs.list_marathons(session, today))
        )
        return
    entry = await clubs.participant(session, marathon.id, user.id)
    await ui.render(
        callback,
        views.marathon_card(
            marathon,
            participants=await clubs.participants_count(session, marathon.id),
            joined=entry is not None,
            completed=entry is not None and entry.completed_at is not None,
            current=await clubs.progress(session, marathon, user.id, settings.tz),
            standings=await clubs.standings(session, marathon, settings.tz),
            today=today,
        ),
    )


@router.callback_query(_is("mar"))
async def on_marathon(
    callback: CallbackQuery,
    callback_data: CommCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await _show_marathon(callback, session, settings, callback_data.id, user)


@router.callback_query(_is("mar_join"))
async def on_marathon_join(
    callback: CallbackQuery,
    callback_data: CommCb,
    user: User,
    session: AsyncSession,
    settings: Settings,
    callback_answer: CallbackAnswer,
) -> None:
    marathon = await clubs.get_marathon(session, callback_data.id)
    if marathon is not None:
        try:
            await clubs.join(session, marathon, user.id, local_today(settings.tz))
            callback_answer.text = texts.MARATHON_JOINED
        except InvalidInputError:
            callback_answer.text = texts.STALE_BUTTON
    await _show_marathon(callback, session, settings, callback_data.id, user)


# ───────────────────────────── Taklif ─────────────────────────────


@router.callback_query(_is("invite"))
async def on_invite(callback: CallbackQuery, user: User, session: AsyncSession, bot: Bot) -> None:
    code = await referral.ensure_code(session, user)
    me = await bot.me()
    link = f"https://t.me/{me.username}?start={referral.PAYLOAD_PREFIX}{code}"
    await ui.render(callback, views.invite_screen(link, await referral.stats(session, user.id)))
