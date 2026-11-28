"""📊 Statistikam: hafta / oy / yil / umumiy."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import ui
from marifa.bot.callbacks import NavCb, Section, StatsCb
from marifa.bot.filters.access import OnboardedFilter
from marifa.bot.views import reading as views
from marifa.config import Settings
from marifa.core.timeutils import local_today
from marifa.db.models import User
from marifa.services import goals, reading_stats
from marifa.services.reading_stats import StatsRange

router = Router(name="stats")
router.callback_query.filter(OnboardedFilter())


async def show_stats(
    event: CallbackQuery | Message,
    *,
    user: User,
    session: AsyncSession,
    settings: Settings,
    stats_range: StatsRange = StatsRange.WEEK,
    notice: str | None = None,
) -> None:
    today = local_today(settings.tz)
    summary = await reading_stats.summary(session, user.id, stats_range, today, settings.tz)
    progress = [
        await reading_stats.goal_progress(session, goal, today, settings.tz)
        for goal in await goals.list_active(session, user.id)
    ]
    screen = views.stats_screen(summary, progress)
    await ui.render(event, ui.with_notice(screen, notice) if notice else screen)


@router.callback_query(NavCb.filter(F.to == Section.STATS))
async def on_stats(
    callback: CallbackQuery,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    await show_stats(callback, user=user, session=session, settings=settings)


@router.callback_query(StatsCb.filter())
async def on_stats_range(
    callback: CallbackQuery,
    callback_data: StatsCb,
    state: FSMContext,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await state.clear()
    try:
        stats_range = StatsRange(callback_data.r)
    except ValueError:
        stats_range = StatsRange.WEEK
    await show_stats(
        callback, user=user, session=session, settings=settings, stats_range=stats_range
    )
