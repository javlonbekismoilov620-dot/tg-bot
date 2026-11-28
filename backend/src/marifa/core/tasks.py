"""Kunlik vazifalar: har kuni bir xil 5 ta foydali odat, bajarilishi hodisalardan aniqlanadi."""

from __future__ import annotations

from dataclasses import dataclass

DAILY_PAGES_TASK = 20
ALL_TASKS_BONUS = (10, 20)  # (tanga, XP)


@dataclass(frozen=True, slots=True)
class DailyTask:
    code: str
    emoji: str
    title: str
    coins: int
    xp: int


DAILY_TASKS: tuple[DailyTask, ...] = (
    DailyTask("read_pages", "📖", f"{DAILY_PAGES_TASK} sahifa o‘qish", 5, 10),
    DailyTask("write_note", "📝", "Kitob haqida fikr yozish", 5, 10),
    DailyTask("discover_book", "🔎", "Yangi kitob bilan tanishish", 3, 5),
    DailyTask("quiz", "🧩", "Viktorina ishlash", 5, 10),
    DailyTask("check_goals", "🎯", "O‘z maqsadini tekshirish", 2, 5),
)

TASKS_BY_CODE: dict[str, DailyTask] = {task.code: task for task in DAILY_TASKS}
