"""Javon, o‘qish qaydi va statistika ekranlari (sof funksiyalar)."""

from __future__ import annotations

from collections.abc import Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton

from marifa.bot import texts
from marifa.bot.callbacks import BookCb, LibCb, LogCb, ShelfCb, StatsCb
from marifa.bot.keyboards.common import builder, button, nav_row
from marifa.bot.nav import Origin, OriginKind
from marifa.bot.views.format import e, format_number, goal_text, progress_bar
from marifa.bot.views.library import _pagination, _short, book_button
from marifa.bot.views.screens import Screen
from marifa.db.models import Book, ShelfEntry, ShelfStatus
from marifa.db.models.reading import MAX_NOTE_LENGTH, MAX_PAGES_PER_LOG
from marifa.services.catalog import Page
from marifa.services.reading_stats import GoalProgress, StatsRange, Summary
from marifa.services.shelf import SECTIONS, BookReaderStats, ShelfItem, ShelfSection

BAR_WIDTH = 12


def duration(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return texts.MINUTES_LABEL.format(n=rest)
    if rest == 0:
        return texts.HOURS_LABEL.format(h=hours)
    return texts.HOURS_MINUTES_LABEL.format(h=hours, m=rest)


def section_index(section: ShelfSection) -> int:
    return SECTIONS.index(section)


# ───────────────────────────── Kitob kartochkasidagi javon bloki ─────────────────────────────


def shelf_block(entry: ShelfEntry | None, book: Book) -> str:
    if entry is None:
        return ""
    progress = ""
    if entry.current_page and entry.status != ShelfStatus.FINISHED:
        progress = (
            texts.BOOK_SHELF_PROGRESS_OF.format(
                page=format_number(entry.current_page), total=format_number(book.page_count)
            )
            if book.page_count
            else texts.BOOK_SHELF_PROGRESS.format(page=format_number(entry.current_page))
        )
    note = ""
    if entry.note:
        short = entry.note if len(entry.note) <= 200 else entry.note[:199].rstrip() + "…"
        note = texts.BOOK_SHELF_NOTE.format(note=e(short))
    return texts.BOOK_SHELF.format(
        status=texts.SHELF_STATUS[entry.status],
        progress=progress,
        favorite=texts.BOOK_SHELF_FAVORITE if entry.is_favorite else "",
        rating=texts.BOOK_SHELF_RATING.format(stars=texts.STARS[entry.rating])
        if entry.rating
        else "",
        note=note,
    )


def readers_line(stats: BookReaderStats | None) -> str:
    if stats is None:
        return ""
    parts: list[str] = []
    if stats.rating_count and stats.rating_avg is not None:
        avg = f"{stats.rating_avg:.1f}".replace(".", ",")
        parts.append(texts.BOOK_RATING.format(avg=avg, count=format_number(stats.rating_count)))
    if stats.readers:
        parts.append(texts.BOOK_READERS.format(count=format_number(stats.readers)))
    if stats.reading_now:
        parts.append(texts.BOOK_READING_NOW.format(count=format_number(stats.reading_now)))
    return "\n" + "  ·  ".join(parts) if parts else ""


def shelf_buttons(
    book: Book, entry: ShelfEntry | None, origin: Origin
) -> list[list[InlineKeyboardButton]]:
    o = origin.encode()
    rows: list[list[InlineKeyboardButton]] = []
    fav = button(
        texts.BTN_FAVORITE_ON
        if entry is not None and entry.is_favorite
        else texts.BTN_FAVORITE_OFF,
        ShelfCb(a="fav", b=book.id, o=o),
    )
    if entry is None:
        rows.append([button(texts.BTN_ADD_TO_SHELF, ShelfCb(a="st", b=book.id, o=o)), fav])
        return rows
    status = texts.SHELF_STATUS[entry.status]
    rows.append(
        [button(texts.BTN_SHELF_STATUS.format(status=status), ShelfCb(a="st", b=book.id, o=o)), fav]
    )
    if entry.status == ShelfStatus.FINISHED:
        rows.append(
            [
                button(texts.BTN_RATE, ShelfCb(a="rate", b=book.id, o=o)),
                button(texts.BTN_NOTE, ShelfCb(a="note", b=book.id, o=o)),
            ]
        )
    else:
        rows.append([button(texts.BTN_LOG_READING, LogCb(a="start", b=book.id, o=o))])
        rows.append([button(texts.BTN_NOTE, ShelfCb(a="note", b=book.id, o=o))])
    rows.append([button(texts.BTN_REMOVE, ShelfCb(a="rm", b=book.id, o=o))])
    return rows


# ───────────────────────────── Javon amallari ─────────────────────────────


def _back_to_book(book: Book, origin: Origin) -> list[InlineKeyboardButton]:
    return nav_row(BookCb(id=book.id, o=origin.encode()), home=False)


def pick_status(book: Book, entry: ShelfEntry | None, origin: Origin) -> Screen:
    kb = builder()
    o = origin.encode()
    for status in ShelfStatus:
        label = texts.SHELF_STATUS[status.value]
        if entry is not None and entry.status == status:
            label = f"{texts.SELECTED_MARK} {label}"
        kb.row(button(label, ShelfCb(a="set", b=book.id, v=status.value, o=o)))
    kb.row(*_back_to_book(book, origin))
    return Screen(texts.PICK_STATUS.format(title=e(book.title)), kb.as_markup())


def rate_prompt(book: Book, origin: Origin, *, just_finished: bool) -> Screen:
    kb = builder()
    o = origin.encode()
    kb.row(*(button(f"{n} ⭐", ShelfCb(a="r", b=book.id, v=str(n), o=o)) for n in range(1, 6)))
    if just_finished:
        kb.row(button(texts.BTN_RATE_LATER, BookCb(id=book.id, o=o)))
        text = texts.FINISHED_RATE_PROMPT.format(title=e(book.title))
    else:
        kb.row(*_back_to_book(book, origin))
        text = texts.RATE_PROMPT.format(title=e(book.title))
    return Screen(text, kb.as_markup())


def remove_confirm(book: Book, origin: Origin) -> Screen:
    kb = builder()
    o = origin.encode()
    kb.row(
        button(texts.BTN_REMOVE_YES, ShelfCb(a="rmok", b=book.id, o=o)),
        button(texts.BTN_REMOVE_NO, ShelfCb(a="back", b=book.id, o=o)),
    )
    return Screen(texts.REMOVE_CONFIRM.format(title=e(book.title)), kb.as_markup())


def note_prompt(book: Book, entry: ShelfEntry | None, origin: Origin) -> Screen:
    kb = builder()
    kb.row(*_back_to_book(book, origin))
    current = (
        texts.NOTE_CURRENT.format(note=e(entry.note)) if entry is not None and entry.note else ""
    )
    return Screen(
        texts.NOTE_PROMPT.format(title=e(book.title), max=MAX_NOTE_LENGTH, current=current),
        kb.as_markup(),
    )


# ───────────────────────────── Javon sahifalari ─────────────────────────────


def shelf_home(counts: dict[ShelfSection, int]) -> Screen:
    kb = builder()
    if not any(counts.values()):
        kb.row(button(texts.BTN_LIBRARY, LibCb(v="home")), *nav_row())
        return Screen(texts.SHELF_HOME_EMPTY, kb.as_markup())
    lines = []
    for section in SECTIONS:
        label = texts.SHELF_STATUS[section.value]
        lines.append(texts.SHELF_LINE.format(label=label, count=format_number(counts[section])))
        if counts[section]:
            kb.row(button(f"{label} · {counts[section]}", LibCb(v="sh", id=section_index(section))))
    kb.row(button(texts.BTN_LOG, LogCb(a="pick")), button(texts.MENU_STATS, StatsCb()))
    kb.row(button(texts.BTN_LIBRARY, LibCb(v="home")), *nav_row())
    return Screen(texts.SHELF_HOME.format(lines="\n".join(lines)), kb.as_markup())


def shelf_section(section: ShelfSection, page: Page[ShelfItem]) -> Screen:
    kb = builder()
    index = section_index(section)
    title = f"<b>{texts.SHELF_STATUS[section.value]}</b>"
    if page.total == 0:
        kb.row(*nav_row(LibCb(v="shelf")))
        return Screen(f"{title}\n\n{texts.SHELF_SECTION_EMPTY}", kb.as_markup())
    origin = Origin(OriginKind.SHELF, index, page.page)
    for item in page.items:
        kb.row(book_button(item.book, origin))
    if row := _pagination(page, lambda p: LibCb(v="sh", id=index, p=p)):
        kb.row(*row)
    kb.row(*nav_row(LibCb(v="shelf")))
    suffix = texts.LIST_PAGE.format(page=page.page + 1, pages=page.pages) if page.pages > 1 else ""
    return Screen(
        texts.LIST_HEADER.format(title=title, count=format_number(page.total), page=suffix),
        kb.as_markup(),
    )


# ───────────────────────────── O‘qish qaydi ─────────────────────────────

PAGE_CHOICES = (10, 20, 30, 50, 100)
MINUTE_CHOICES = (15, 30, 45, 60, 90, 120)


def log_pick_book(items: Sequence[ShelfItem]) -> Screen:
    kb = builder()
    stats_origin = Origin(OriginKind.STATS).encode()
    for item in items:
        kb.row(button(_short(item.book.title), LogCb(a="start", b=item.book.id, o=stats_origin)))
    kb.row(button(texts.BTN_LOG_OTHER, LogCb(a="start", b=0, o=stats_origin)))
    kb.row(*nav_row(StatsCb()))
    return Screen(texts.LOG_PICK_BOOK, kb.as_markup())


def log_ask_pages(title: str, back: CallbackData) -> Screen:
    kb = builder()
    kb.row(*(button(str(n), LogCb(a="pg", v=str(n))) for n in PAGE_CHOICES))
    kb.row(*nav_row(back, home=False))
    return Screen(
        texts.LOG_ASK_PAGES.format(title=e(title), max=format_number(MAX_PAGES_PER_LOG)),
        kb.as_markup(),
    )


def log_ask_minutes(pages: int) -> Screen:
    kb = builder()
    buttons = [button(duration(n), LogCb(a="min", v=str(n))) for n in MINUTE_CHOICES]
    for index in range(0, len(buttons), 3):
        kb.row(*buttons[index : index + 3])
    kb.row(button(texts.BTN_MINUTES_SKIP, LogCb(a="min", v="0")))
    return Screen(texts.LOG_ASK_MINUTES.format(pages=format_number(pages)), kb.as_markup())


def log_saved_notice(pages: int, minutes: int, today_pages: int) -> str:
    return texts.LOG_SAVED.format(
        pages=format_number(pages),
        minutes=texts.LOG_SAVED_MINUTES.format(minutes=duration(minutes)) if minutes else "",
        today=format_number(today_pages),
    )


# ───────────────────────────── Statistika ─────────────────────────────


def _chart(labels: Sequence[str], values: Sequence[int]) -> str:
    peak = max(values, default=0)
    width = max(len(label) for label in labels) if labels else 0
    rows = []
    for label, value in zip(labels, values, strict=True):
        length = round(value * BAR_WIDTH / peak) if peak else 0
        bar = "▇" * length if value else ""
        if value and not bar:
            bar = "▏"
        rows.append(f"{label.ljust(width)} {bar} {format_number(value) if value else ''}".rstrip())
    return "\n".join(rows)


def chart_for(summary: Summary) -> str:
    if not any(summary.series):
        return ""
    if summary.range is StatsRange.WEEK:
        return _chart(texts.WEEKDAYS_SHORT, summary.series)
    if summary.range is StatsRange.MONTH:
        weeks = [sum(summary.series[i : i + 7]) for i in range(0, len(summary.series), 7)]
        labels = [texts.WEEK_LABEL.format(n=i + 1) for i in range(len(weeks))]
        return _chart(labels, weeks)
    if summary.range is StatsRange.YEAR:
        return _chart(texts.MONTHS_SHORT, summary.series)
    return ""


def goal_lines(progress: Sequence[GoalProgress]) -> str:
    parts = []
    for item in progress:
        parts.append(
            texts.STATS_GOAL.format(
                goal=goal_text(item.goal.period, item.goal.unit, item.goal.target),
                current=format_number(item.current),
                target=format_number(item.target),
                percent=item.percent,
                bar=progress_bar(item.percent) + (texts.STATS_GOAL_DONE if item.done else ""),
            )
        )
    return "".join(parts)


def stats_screen(summary: Summary, goals: Sequence[GoalProgress]) -> Screen:
    chart = chart_for(summary)
    has_data = summary.pages or summary.minutes or summary.books_finished
    if summary.elapsed_days is not None:
        days = texts.STATS_DAYS.format(days=summary.reading_days, elapsed=summary.elapsed_days)
    else:
        days = texts.STATS_DAYS_ALL.format(days=summary.reading_days)
    text = texts.STATS.format(
        title=texts.STATS_TITLES[summary.range.value],
        pages=format_number(summary.pages),
        minutes=duration(summary.minutes),
        books=format_number(summary.books_finished),
        days=days,
        streak=summary.streak.current,
        best=summary.streak.best,
        genre=e(summary.top_category) if summary.top_category else texts.STATS_NO_GENRE,
        chart=texts.STATS_CHART.format(rows=chart) if chart else "",
        goals=goal_lines(goals),
    )
    if not has_data and summary.range is not StatsRange.ALL:
        text += texts.STATS_EMPTY_HINT
    kb = builder()
    kb.row(
        *(
            button(
                f"{texts.SELECTED_MARK} {label}" if key == summary.range.value else label,
                StatsCb(r=key),
            )
            for key, label in texts.STATS_TABS.items()
        )
    )
    kb.row(button(texts.BTN_LOG, LogCb(a="pick")), button(texts.BTN_MY_SHELF, LibCb(v="shelf")))
    kb.row(*nav_row())
    return Screen(text, kb.as_markup())
