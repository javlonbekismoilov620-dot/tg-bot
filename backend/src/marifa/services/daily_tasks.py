"""Kunlik vazifalar holati va bajarilishini qayd etish."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.tasks import DAILY_PAGES_TASK, DAILY_TASKS, DailyTask
from marifa.db.models import DailyTaskCompletion
from marifa.services import shelf


async def done_codes(session: AsyncSession, user_id: int, day: date) -> set[str]:
    rows = await session.execute(
        select(DailyTaskCompletion.task_code).where(
            DailyTaskCompletion.user_id == user_id, DailyTaskCompletion.day == day
        )
    )
    return set(rows.scalars())


async def complete(session: AsyncSession, user_id: int, day: date, code: str) -> bool:
    """Vazifani bajarilgan deb belgilaydi. Bugun birinchi marta bo‘lsa `True`."""
    inserted = (
        await session.execute(
            insert(DailyTaskCompletion)
            .values(user_id=user_id, day=day, task_code=code)
            .on_conflict_do_nothing()
            .returning(DailyTaskCompletion.task_code)
        )
    ).scalar_one_or_none()
    return inserted is not None


@dataclass(frozen=True, slots=True)
class TaskState:
    task: DailyTask
    done: bool
    progress: str | None = None


async def today(session: AsyncSession, user_id: int, day: date) -> Sequence[TaskState]:
    done = await done_codes(session, user_id, day)
    pages = await shelf.pages_on(session, user_id, day)
    states = []
    for task in DAILY_TASKS:
        progress = None
        if task.code == "read_pages" and task.code not in done:
            progress = f"{min(pages, DAILY_PAGES_TASK)}/{DAILY_PAGES_TASK}"
        states.append(TaskState(task=task, done=task.code in done, progress=progress))
    return states
