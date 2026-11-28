"""Fon vazifalari: o‘qish eslatmalari va ommaviy xabarlar.

Har daqiqada vaqti kelgan foydalanuvchilar atomar `UPDATE … RETURNING` bilan “band qilinadi” —
bot bir nechta nusxada ishlasa ham eslatma ikki marta yuborilmaydi. Bugun o‘qigan foydalanuvchiga
eslatma yuborilmaydi. Botni bloklagan foydalanuvchiga eslatmalar avtomatik o‘chiriladi.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
from sqlalchemy import and_, or_, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.bot import texts
from marifa.bot.callbacks import LibCb, LogCb
from marifa.bot.keyboards.common import builder, button
from marifa.config import Settings
from marifa.core.timeutils import to_local, utcnow
from marifa.db.models import BroadcastStatus, User
from marifa.logging import get_logger
from marifa.services import broadcasts, reading_stats, shelf

log = get_logger(__name__)

#: Bot qayta ishga tushsa yoki sekinlashsa ham eslatma o‘tkazib yuborilmasligi uchun oyna.
WINDOW = timedelta(minutes=10)
SEND_DELAY_SECONDS = 0.05  # Telegram cheklovlari: ~30 xabar/soniya


def _keyboard():  # type: ignore[no-untyped-def]
    kb = builder()
    kb.row(
        button(texts.BTN_LOG, LogCb(a="pick")),
        button(texts.BTN_MY_SHELF, LibCb(v="shelf")),
    )
    return kb.as_markup()


async def claim_due(session: AsyncSession, now: datetime, settings: Settings) -> list[int]:
    local = to_local(now, settings.tz)
    today = local.date()
    current = local.time().replace(second=0, microsecond=0)
    earliest = (local - WINDOW).time().replace(second=0, microsecond=0)
    # Yarim tun atrofida oyna ikki kunga bo‘linmasligi uchun faqat bugungi vaqtlar.
    window = (
        and_(User.reminder_time <= current, User.reminder_time >= earliest)
        if earliest <= current
        else User.reminder_time <= current
    )
    claimed = await session.execute(
        update(User)
        .where(
            User.reminder_time.is_not(None),
            window,
            User.onboarded_at.is_not(None),
            User.is_blocked.is_(False),
            User.bot_blocked_at.is_(None),
            or_(User.last_reminder_on.is_(None), User.last_reminder_on < today),
        )
        .values(last_reminder_on=today)
        .returning(User.id)
    )
    return list(claimed.scalars())


async def send_due_reminders(
    bot: Bot,
    sessionmaker: async_sessionmaker[AsyncSession],
    settings: Settings,
    now: datetime | None = None,
) -> int:
    now = now or utcnow()
    today = to_local(now, settings.tz).date()
    sent = 0
    async with sessionmaker() as session:
        user_ids = await claim_due(session, now, settings)
        await session.commit()
        for user_id in user_ids:
            user = await session.get(User, user_id)
            if user is None or await shelf.pages_on(session, user.id, today) > 0:
                continue
            streak = await reading_stats.streak(session, user.id, today)
            text = texts.REMINDER.format(
                streak=texts.REMINDER_STREAK.format(days=streak.current) if streak.current else ""
            )
            try:
                await bot.send_message(user.telegram_id, text, reply_markup=_keyboard())
                sent += 1
            except TelegramRetryAfter as exc:
                await asyncio.sleep(exc.retry_after)
            except TelegramForbiddenError:
                user.bot_blocked_at = now
                user.reminder_time = None
            except TelegramAPIError as exc:
                log.warning("reminder_failed", user_id=user.id, error=str(exc))
            await asyncio.sleep(SEND_DELAY_SECONDS)
        await session.commit()
    if sent:
        log.info("reminders_sent", count=sent)
    return sent


async def reminder_loop(
    bot: Bot, sessionmaker: async_sessionmaker[AsyncSession], settings: Settings
) -> None:
    while True:
        try:
            await send_due_reminders(bot, sessionmaker, settings)
        except Exception:
            log.exception("reminder_loop_failed")
        await asyncio.sleep(60 - utcnow().second)


# ───────────────────────────── Ommaviy xabarlar ─────────────────────────────

BROADCAST_BATCH = 25
BROADCAST_IDLE_SECONDS = 5


async def send_broadcast_batch(
    bot: Bot, sessionmaker: async_sessionmaker[AsyncSession], *, batch: int = BROADCAST_BATCH
) -> bool:
    """Bitta bosqich: navbatdagi `batch` ta kitobxonga yuboradi. Ish bo‘lsa — `True`."""
    async with sessionmaker() as session:
        claimed = await broadcasts.claim(session, batch)
        if claimed is None:
            return False
        broadcast, users = claimed
        if not users:
            await broadcasts.finish(session, broadcast)
            await session.commit()
            log.info(
                "broadcast_done", id=broadcast.id, sent=broadcast.sent, failed=broadcast.failed
            )
            return True
        if broadcast.status == BroadcastStatus.PENDING:
            broadcast.status = BroadcastStatus.SENDING.value
            broadcast.started_at = utcnow()
        for user in users:
            for attempt in range(2):
                try:
                    await bot.send_message(user.telegram_id, broadcast.text, parse_mode=None)
                    broadcast.sent += 1
                    break
                except TelegramRetryAfter as exc:
                    if attempt:
                        broadcast.failed += 1
                    else:
                        await asyncio.sleep(exc.retry_after)
                except TelegramForbiddenError:
                    user.bot_blocked_at = utcnow()
                    broadcast.failed += 1
                    break
                except TelegramAPIError as exc:
                    log.warning("broadcast_send_failed", user_id=user.id, error=str(exc))
                    broadcast.failed += 1
                    break
            broadcast.cursor_user_id = user.id
            await asyncio.sleep(SEND_DELAY_SECONDS)
        await session.commit()
        return True


async def broadcast_loop(bot: Bot, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
    while True:
        try:
            busy = await send_broadcast_batch(bot, sessionmaker)
        except Exception:
            log.exception("broadcast_loop_failed")
            busy = False
        if not busy:
            await asyncio.sleep(BROADCAST_IDLE_SECONDS)
