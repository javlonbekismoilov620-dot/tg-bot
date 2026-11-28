"""Marralar, kunlik vazifalar, yutuqlar va tanga do‘koni ekranlari."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from zoneinfo import ZoneInfo

from marifa.bot import texts
from marifa.bot.callbacks import Act, CoinCb, GoalCb, NavCb, QuizCb, Section
from marifa.bot.keyboards import pickers
from marifa.bot.keyboards.common import builder, button, nav_row
from marifa.bot.views.format import e, format_number, goal_text, progress_bar
from marifa.bot.views.screens import Screen
from marifa.core.shop import SHOP_ITEMS, ItemKind, ShopItem
from marifa.core.tasks import ALL_TASKS_BONUS
from marifa.core.timeutils import format_uz_date
from marifa.db.models import ReadingGoal, User
from marifa.services.achievements import AchievementState
from marifa.services.daily_tasks import TaskState
from marifa.services.reading_stats import GoalProgress


def goal_cb(act: Act, val: str = "") -> GoalCb:
    return GoalCb(act=act.value, val=val)


# ───────────────────────────── Marralarim ─────────────────────────────


def goals_screen(progress: Sequence[GoalProgress], completed: int) -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_GOAL_ADD, GoalCb(act="add")))
    if progress:
        kb.row(button(texts.BTN_GOAL_DELETE, GoalCb(act="del")))
    kb.row(button(texts.BTN_DAILY_TASKS, GoalCb(act="tasks")))
    kb.row(*nav_row())
    if not progress:
        return Screen(texts.GOALS_EMPTY, kb.as_markup())
    items = "\n\n".join(
        texts.GOAL_ITEM.format(
            goal=goal_text(p.goal.period, p.goal.unit, p.goal.target),
            done=texts.GOAL_DONE_MARK if p.done else "",
            bar=progress_bar(p.percent),
            current=format_number(p.current),
            target=format_number(p.target),
            percent=p.percent,
            period_note=texts.GOAL_PERIOD_NOTES[p.goal.period],
        )
        for p in progress
    )
    return Screen(
        texts.GOALS.format(items=items, completed=completed, hint=texts.GOALS_HINT),
        kb.as_markup(),
    )


def goal_add_screen() -> Screen:
    return Screen(
        texts.GOAL_ADD_PROMPT,
        pickers.goal_keyboard(
            goal_cb, back=NavCb(to=Section.GOALS), allow_skip=False, allow_remove=False
        ),
    )


def goal_delete_screen(active: Sequence[ReadingGoal]) -> Screen:
    kb = builder()
    for goal in active:
        kb.row(
            button(
                f"🗑 {goal_text(goal.period, goal.unit, goal.target)}",
                GoalCb(act="del_ok", val=str(goal.id)),
            )
        )
    kb.row(*nav_row(NavCb(to=Section.GOALS), home=False))
    return Screen(texts.GOAL_DELETE_PROMPT, kb.as_markup())


# ───────────────────────────── Kunlik vazifalar ─────────────────────────────


def tasks_screen(states: Sequence[TaskState]) -> Screen:
    items = "\n".join(
        texts.TASK_ITEM.format(
            mark=texts.TASK_DONE_MARK if s.done else texts.TASK_OPEN_MARK,
            emoji=s.task.emoji,
            title=s.task.title,
            progress=texts.TASK_PROGRESS.format(value=s.progress) if s.progress else "",
            coins=s.task.coins,
        )
        for s in states
    )
    done = sum(s.done for s in states)
    bonus = (
        texts.TASKS_ALL_DONE
        if done == len(states)
        else texts.TASKS_BONUS.format(coins=ALL_TASKS_BONUS[0])
    )
    kb = builder()
    kb.row(
        button(texts.MENU_LIBRARY, NavCb(to=Section.LIBRARY)),
        button(texts.BTN_QUIZ, QuizCb(a="home")),
    )
    kb.row(button(texts.MENU_GOALS, NavCb(to=Section.GOALS)))
    kb.row(*nav_row())
    return Screen(
        texts.TASKS.format(items=items, done=done, total=len(states), bonus=bonus), kb.as_markup()
    )


# ───────────────────────────── Yutuqlar ─────────────────────────────


def achievements_screen(states: Sequence[AchievementState], tz: ZoneInfo) -> Screen:
    unlocked = [s for s in states if s.is_unlocked]
    locked = [s for s in states if not s.is_unlocked]
    lines = [
        texts.ACHIEVEMENT_UNLOCKED.format(
            emoji=s.achievement.emoji,
            title=s.achievement.title,
            tier=texts.TIER_NAMES[s.achievement.tier.value],
            when=format_uz_date(s.unlocked_at, tz) if s.unlocked_at else "",
        )
        for s in unlocked
    ]
    lines += [
        texts.ACHIEVEMENT_LOCKED.format(
            emoji=s.achievement.emoji,
            title=s.achievement.title,
            description=s.achievement.description,
            bar=progress_bar(int(s.progress * 100 / s.achievement.threshold)),
            progress=format_number(s.progress),
            threshold=format_number(s.achievement.threshold),
        )
        for s in locked
    ]
    kb = builder()
    kb.row(*nav_row())
    return Screen(
        texts.ACHIEVEMENTS.format(
            unlocked=len(unlocked), total=len(states), items="\n\n".join(lines)
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Do‘kon ─────────────────────────────


def _worn(user: User, item: ShopItem) -> bool:
    worn = user.profile_frame if item.kind is ItemKind.FRAME else user.profile_badge
    return worn == item.code


def shop_screen(user: User, owned: Collection[str]) -> Screen:
    lines = []
    kb = builder()
    for item in SHOP_ITEMS:
        state = ""
        if item.code in owned:
            state = texts.SHOP_WORN if _worn(user, item) else texts.SHOP_OWNED
        lines.append(
            texts.SHOP_ITEM.format(
                emoji=item.emoji, title=e(item.title), price=format_number(item.price), state=state
            )
        )
        if item.code in owned:
            label = texts.SHOP_UNWEAR if _worn(user, item) else texts.SHOP_WEAR
            kb.row(
                button(
                    label.format(emoji=item.emoji, title=item.title),
                    CoinCb(act="wear", v=item.code),
                )
            )
        else:
            kb.row(
                button(
                    texts.SHOP_BUY.format(
                        emoji=item.emoji, title=item.title, price=format_number(item.price)
                    ),
                    CoinCb(act="buy", v=item.code),
                )
            )
    kb.row(*nav_row(NavCb(to=Section.COINS)))
    return Screen(
        texts.SHOP.format(balance=format_number(user.coin_balance), items="\n".join(lines)),
        kb.as_markup(),
    )


def shop_confirm(item: ShopItem, balance: int) -> Screen:
    kb = builder()
    kb.row(
        button(texts.BTN_BUY_YES, CoinCb(act="buy_ok", v=item.code)),
        button(texts.BTN_REMOVE_NO, CoinCb(act="shop")),
    )
    return Screen(
        texts.SHOP_CONFIRM.format(
            emoji=item.emoji,
            title=e(item.title),
            price=format_number(item.price),
            balance=format_number(balance),
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Eslatmalar ─────────────────────────────

REMINDER_TIMES = ("07:00", "08:00", "12:00", "18:00", "20:00", "21:00", "22:00", "23:00")


def reminder_picker(current: str | None) -> Screen:
    from marifa.bot.callbacks import SetCb

    kb = builder()
    buttons = [
        button(
            f"{texts.SELECTED_MARK} {value}" if value == current else value,
            SetCb(act=Act.REMINDER_SET.value, val=value.replace(":", "")),
        )
        for value in REMINDER_TIMES
    ]
    for index in range(0, len(buttons), 4):
        kb.row(*buttons[index : index + 4])
    kb.row(button(texts.BTN_REMINDER_OFF, SetCb(act=Act.REMINDER_SET.value, val="off")))
    kb.row(*nav_row(SetCb(act=Act.CANCEL.value), home=False))
    return Screen(texts.SET_REMINDER, kb.as_markup())
