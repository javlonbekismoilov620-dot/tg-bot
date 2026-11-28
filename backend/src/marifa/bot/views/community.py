"""👥 Kitobxonlar bo‘limi ekranlari: reyting, profillar, sharhlar, viktorina, klublar, marafonlar."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from aiogram.types import InlineKeyboardButton

from marifa.bot import texts
from marifa.bot.callbacks import BookCb, CommCb, ModCb, NavCb, QuizCb, RevCb, Section
from marifa.bot.keyboards.common import builder, button, nav_row
from marifa.bot.nav import Origin
from marifa.bot.views.format import e, format_number, progress_bar
from marifa.bot.views.screens import Screen
from marifa.core.economy import QUIZ_COINS, QUIZ_MIN_CORRECT, REFERRAL_COINS, REFERRAL_MONTHLY_LIMIT
from marifa.core.levels import level_for_xp
from marifa.core.shop import decorated_name
from marifa.core.timeutils import UZ_MONTHS
from marifa.db.models import Book, Club, Marathon, QuizAttempt, QuizQuestion, Review, User
from marifa.services.catalog import Page
from marifa.services.clubs import ClubRow, Standing
from marifa.services.leaderboard import Metric, Row
from marifa.services.quiz import QuizKind, QuizStats
from marifa.services.readers import PublicProfile
from marifa.services.referral import ReferralStats
from marifa.services.reviews import ModerationItem, ReviewItem


def display_name(user: User) -> str:
    return e(decorated_name(user.name, user.profile_frame, user.profile_badge))


def short_date(value: date) -> str:
    return f"{value.day}-{UZ_MONTHS[value.month - 1]}"


# ───────────────────────────── Bo‘lim ─────────────────────────────


def readers_home(user: User) -> Screen:
    kb = builder()
    kb.row(
        button(texts.BTN_LEADERBOARD, CommCb(a="lb", v="pages", p="week")),
        button(texts.BTN_QUIZ, QuizCb(a="home")),
    )
    kb.row(
        button(texts.BTN_CLUBS, CommCb(a="clubs")),
        button(texts.BTN_MARATHONS, CommCb(a="marathons")),
    )
    kb.row(button(texts.BTN_INVITE, CommCb(a="invite")))
    kb.row(*nav_row())
    hint = "" if user.show_in_leaderboard else texts.READERS_PRIVATE_HINT
    return Screen(texts.READERS.format(privacy_hint=hint), kb.as_markup())


def _home_row() -> list[InlineKeyboardButton]:
    return nav_row(CommCb(a="home"))


# ───────────────────────────── Reyting ─────────────────────────────


def leaderboard(
    metric: Metric, period: str, rows: Sequence[Row], me: Row | None, viewer: User
) -> Screen:
    unit = texts.LEADERBOARD_UNITS[metric.value]
    lines = [
        texts.LEADERBOARD_ROW.format(
            place=texts.MEDALS.get(row.rank, f"{row.rank}."),
            name=display_name(row.user),
            value=f"{format_number(row.value)} {unit}",
        )
        for row in rows
    ]
    if not viewer.show_in_leaderboard:
        me_line = texts.LEADERBOARD_ME_HIDDEN
    elif me is not None:
        me_line = texts.LEADERBOARD_ME.format(
            rank=me.rank, value=f"{format_number(me.value)} {unit}"
        )
    else:
        me_line = texts.LEADERBOARD_ME_NONE
    kb = builder()
    for row in rows[:5]:
        if row.user.id != viewer.id:
            kb.row(
                button(
                    f"👤 {decorated_name(row.user.name, row.user.profile_frame, row.user.profile_badge)}",
                    CommCb(a="user", id=row.user.id, v=metric.value, p=period),
                )
            )
    kb.row(
        *(
            button(
                f"{texts.SELECTED_MARK} {label}" if key == metric.value else label,
                CommCb(a="lb", v=key, p=period),
            )
            for key, label in list(texts.LEADERBOARD_METRICS.items())[:2]
        )
    )
    kb.row(
        *(
            button(
                f"{texts.SELECTED_MARK} {label}" if key == metric.value else label,
                CommCb(a="lb", v=key, p=period),
            )
            for key, label in list(texts.LEADERBOARD_METRICS.items())[2:]
        )
    )
    kb.row(
        *(
            button(
                f"{texts.SELECTED_MARK} {label}" if key == period else label,
                CommCb(a="lb", v=metric.value, p=key),
            )
            for key, label in texts.LEADERBOARD_PERIODS.items()
        )
    )
    kb.row(*_home_row())
    return Screen(
        texts.LEADERBOARD.format(
            metric=texts.LEADERBOARD_METRICS[metric.value],
            period=texts.LEADERBOARD_PERIODS[period],
            rows="\n".join(lines) if lines else texts.LEADERBOARD_EMPTY,
            me=me_line,
        ),
        kb.as_markup(),
    )


def public_profile(profile: PublicProfile | None, back: CommCb) -> Screen:
    kb = builder()
    kb.row(*nav_row(back))
    if profile is None:
        return Screen(texts.PROFILE_IS_PRIVATE, kb.as_markup())
    level = level_for_xp(profile.user.xp).level
    recent = ""
    if profile.recent:
        recent = texts.PUBLIC_PROFILE_RECENT.format(
            items="\n".join(f"• {e(book.title)}" for book in profile.recent)
        )
    return Screen(
        texts.PUBLIC_PROFILE.format(
            name=display_name(profile.user),
            level_emoji=level.emoji,
            level_title=level.title,
            level_number=level.number,
            books=format_number(profile.books),
            pages=format_number(profile.pages),
            achievements=profile.achievements,
            reviews=profile.reviews,
            recent=recent,
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Sharhlar ─────────────────────────────


def reviews_screen(
    book: Book, page: Page[ReviewItem], own: Review | None, viewer: User, origin: Origin
) -> Screen:
    o = origin.encode()
    kb = builder()
    if page.total == 0:
        text = texts.REVIEWS_EMPTY.format(title=e(book.title))
    else:
        blocks = []
        for index, item in enumerate(page.items, start=1 + page.page * page.page_size):
            review = item.review
            blocks.append(
                texts.REVIEW_ITEM.format(
                    n=index,
                    author=display_name(item.author),
                    stars=texts.REVIEW_STARS.format(stars=texts.STARS[review.rating])
                    if review.rating
                    else "",
                    text=e(review.text),
                    helpful=review.helpful_count,
                )
            )
            if review.user_id != viewer.id:
                label = texts.BTN_HELPFUL_ON if item.voted else texts.BTN_HELPFUL
                kb.row(
                    button(
                        label.format(n=index),
                        RevCb(a="vote", id=review.id, b=book.id, p=page.page, o=o),
                    ),
                    button(
                        texts.BTN_REPORT.format(n=index),
                        RevCb(a="rep", id=review.id, b=book.id, p=page.page, o=o),
                    ),
                )
        suffix = (
            texts.LIST_PAGE.format(page=page.page + 1, pages=page.pages) if page.pages > 1 else ""
        )
        text = texts.REVIEWS.format(title=e(book.title), page=suffix, items="\n\n".join(blocks))
        nav = []
        if page.has_prev:
            nav.append(button(texts.BTN_PREV, RevCb(a="list", b=book.id, p=page.page - 1, o=o)))
        if page.has_next:
            nav.append(
                button(texts.BTN_NEXT_PAGE, RevCb(a="list", b=book.id, p=page.page + 1, o=o))
            )
        if nav:
            kb.row(*nav)
    if own is None:
        kb.row(button(texts.BTN_WRITE_REVIEW, RevCb(a="write", b=book.id, o=o)))
    else:
        kb.row(
            button(texts.BTN_EDIT_REVIEW, RevCb(a="write", b=book.id, o=o)),
            button(texts.BTN_DELETE_REVIEW, RevCb(a="del", b=book.id, o=o)),
        )
    kb.row(*nav_row(BookCb(id=book.id, o=o)))
    return Screen(text, kb.as_markup())


def review_prompt(book: Book, own: Review | None, origin: Origin) -> Screen:
    from marifa.services.reviews import MIN_LENGTH

    kb = builder()
    kb.row(*nav_row(RevCb(a="list", b=book.id, o=origin.encode()), home=False))
    current = texts.NOTE_CURRENT.format(note=e(own.text)) if own else ""
    return Screen(
        texts.REVIEW_PROMPT.format(title=e(book.title), min=MIN_LENGTH, current=current),
        kb.as_markup(),
    )


def report_prompt(review_id: int, book_id: int, page: int, origin: str) -> Screen:
    kb = builder()
    for key, label in texts.REPORT_REASONS.items():
        kb.row(button(label, RevCb(a="repr", id=review_id, b=book_id, p=page, v=key, o=origin)))
    kb.row(*nav_row(RevCb(a="list", b=book_id, p=page, o=origin), home=False))
    return Screen(texts.REPORT_PROMPT, kb.as_markup())


# ───────────────────────────── Viktorina ─────────────────────────────


def quiz_home(stats: QuizStats, done: dict[QuizKind, QuizAttempt | None]) -> Screen:
    kb = builder()
    for kind, label in (
        (QuizKind.DAILY, texts.BTN_QUIZ_DAILY),
        (QuizKind.WEEKLY, texts.BTN_QUIZ_WEEKLY),
    ):
        attempt = done.get(kind)
        mark = texts.QUIZ_DONE_MARK if attempt is not None and attempt.is_finished else ""
        kb.row(button(f"{label}{mark}", QuizCb(a="start", k=kind.value)))
    kb.row(*_home_row())
    return Screen(
        texts.QUIZ_HOME.format(
            min=QUIZ_MIN_CORRECT,
            coins=QUIZ_COINS,
            correct=stats.correct,
            answered=stats.answered,
            finished=stats.finished,
        ),
        kb.as_markup(),
    )


def quiz_question(kind: QuizKind, attempt: QuizAttempt, question: QuizQuestion) -> Screen:
    index = len(attempt.answers)
    kb = builder()
    for option_index, option in enumerate(question.options):
        kb.row(button(option, QuizCb(a="ans", k=kind.value, i=index, v=option_index)))
    kb.row(*nav_row(QuizCb(a="home"), home=False))
    return Screen(
        texts.QUIZ_QUESTION.format(n=index + 1, total=attempt.total, question=e(question.question)),
        kb.as_markup(),
    )


def quiz_feedback(
    kind: QuizKind, attempt: QuizAttempt, question: QuizQuestion, correct: bool, finished: bool
) -> Screen:
    head = (
        texts.QUIZ_FEEDBACK_RIGHT
        if correct
        else texts.QUIZ_FEEDBACK_WRONG.format(answer=e(question.options[question.correct_index]))
    )
    explanation = (
        texts.QUIZ_EXPLANATION.format(text=e(question.explanation)) if question.explanation else ""
    )
    kb = builder()
    label = texts.BTN_QUIZ_RESULT if finished else texts.BTN_QUIZ_NEXT
    kb.row(button(label, QuizCb(a="next", k=kind.value)))
    return Screen(
        texts.QUIZ_QUESTION.format(
            n=len(attempt.answers), total=attempt.total, question=e(question.question)
        )
        + f"\n\n{head}{explanation}",
        kb.as_markup(),
    )


def quiz_result(attempt: QuizAttempt) -> Screen:
    ratio = attempt.correct / attempt.total if attempt.total else 0
    verdict = (
        texts.QUIZ_VERDICT_GREAT
        if ratio >= 0.8
        else texts.QUIZ_VERDICT_OK
        if ratio >= 0.5
        else texts.QUIZ_VERDICT_LOW
    )
    kb = builder()
    kb.row(
        button(texts.BTN_QUIZ, QuizCb(a="home")),
        button(texts.MENU_LIBRARY, NavCb(to=Section.LIBRARY)),
    )
    kb.row(*nav_row())
    return Screen(
        texts.QUIZ_RESULT.format(correct=attempt.correct, total=attempt.total, verdict=verdict),
        kb.as_markup(),
    )


# ───────────────────────────── Klublar ─────────────────────────────


def clubs_screen(rows: Sequence[ClubRow]) -> Screen:
    kb = builder()
    if not rows:
        kb.row(*_home_row())
        return Screen(texts.CLUBS_EMPTY, kb.as_markup())
    for row in rows:
        kb.row(button(f"👥 {row.club.name} · {row.members}", CommCb(a="club", id=row.club.id)))
    kb.row(*_home_row())
    items = "\n".join(
        texts.CLUB_ITEM.format(name=e(row.club.name), members=row.members) for row in rows
    )
    return Screen(texts.CLUBS.format(items=items), kb.as_markup())


def club_card(club: Club, members: int, book: Book | None, is_member: bool) -> Screen:
    kb = builder()
    kb.row(
        button(
            texts.BTN_CLUB_LEAVE if is_member else texts.BTN_CLUB_JOIN,
            CommCb(a="club_join", id=club.id),
        )
    )
    if club.telegram_url and is_member:
        kb.row(InlineKeyboardButton(text=texts.BTN_CLUB_CHAT, url=club.telegram_url))
    if book is not None:
        kb.row(button(texts.BTN_CLUB_BOOK, BookCb(id=book.id)))
    kb.row(*nav_row(CommCb(a="clubs")))
    return Screen(
        texts.CLUB_CARD.format(
            name=e(club.name),
            description=f"{e(club.description)}\n\n" if club.description else "",
            members=members,
            book=texts.CLUB_BOOK.format(title=e(book.title)) if book else "",
            member=texts.CLUB_MEMBER if is_member else "",
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Marafonlar ─────────────────────────────


def _dates(marathon: Marathon) -> str:
    return f"{short_date(marathon.starts_on)} — {short_date(marathon.ends_on)}"


def _target(marathon: Marathon) -> str:
    return texts.MARATHON_UNITS[marathon.unit].format(n=format_number(marathon.target))


def marathons_screen(items: Sequence[Marathon]) -> Screen:
    kb = builder()
    if not items:
        kb.row(*_home_row())
        return Screen(texts.MARATHONS_EMPTY, kb.as_markup())
    for marathon in items:
        kb.row(button(f"🏃 {marathon.title}", CommCb(a="mar", id=marathon.id)))
    kb.row(*_home_row())
    lines = "\n".join(texts.MARATHON_ITEM.format(title=e(m.title), dates=_dates(m)) for m in items)
    return Screen(texts.MARATHONS.format(items=lines), kb.as_markup())


def marathon_card(
    marathon: Marathon,
    *,
    participants: int,
    joined: bool,
    completed: bool,
    current: int,
    standings: Sequence[Standing],
    today: date,
) -> Screen:
    progress = ""
    if joined:
        percent = min(100, int(current * 100 / marathon.target))
        progress = texts.MARATHON_PROGRESS.format(
            current=format_number(current),
            target=format_number(marathon.target),
            bar=progress_bar(percent),
            done=texts.MARATHON_DONE if completed else "",
        )
    if today < marathon.starts_on:
        progress += texts.MARATHON_UPCOMING.format(start=short_date(marathon.starts_on))
    standing_rows = ""
    if standings:
        standing_rows = texts.MARATHON_STANDINGS.format(
            rows="\n".join(
                f"{texts.MEDALS.get(i, f'{i}.')} {display_name(s.user)} — {format_number(s.value)}"
                for i, s in enumerate(standings, start=1)
            )
        )
    kb = builder()
    if not joined:
        kb.row(button(texts.BTN_MARATHON_JOIN, CommCb(a="mar_join", id=marathon.id)))
    kb.row(*nav_row(CommCb(a="marathons")))
    return Screen(
        texts.MARATHON_CARD.format(
            title=e(marathon.title),
            description=f"{e(marathon.description)}\n\n" if marathon.description else "",
            target=_target(marathon),
            dates=_dates(marathon),
            reward=format_number(marathon.reward_coins),
            participants=participants,
            progress=progress,
            standings=standing_rows,
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Taklif ─────────────────────────────


def invite_screen(link: str, stats: ReferralStats) -> Screen:
    from urllib.parse import quote

    kb = builder()
    share = f"https://t.me/share/url?url={quote(link)}&text={quote(texts.fmt(texts.SHARE_TEXT))}"
    kb.row(InlineKeyboardButton(text=texts.BTN_SHARE, url=share))
    kb.row(*_home_row())
    return Screen(
        texts.fmt(
            texts.INVITE,
            coins=REFERRAL_COINS,
            limit=REFERRAL_MONTHLY_LIMIT,
            link=e(link),
            invited=stats.invited,
            active=stats.active,
            earned=format_number(stats.earned),
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Moderatsiya ─────────────────────────────


def moderation_screen(item: ModerationItem | None, open_count: int) -> Screen:
    kb = builder()
    if item is None:
        kb.row(*nav_row())
        return Screen(texts.MODERATION_EMPTY, kb.as_markup())
    review = item.review
    kb.row(
        button(texts.BTN_MOD_KEEP, ModCb(a="keep", id=review.id)),
        button(texts.BTN_MOD_HIDE, ModCb(a="hide", id=review.id)),
    )
    kb.row(button(texts.BTN_MOD_BAN, ModCb(a="ban", id=review.id)))
    kb.row(*nav_row())
    reasons = ", ".join(texts.REPORT_REASONS.get(r, r) for r in item.reasons)
    return Screen(
        texts.MODERATION.format(
            open=open_count,
            item=texts.MODERATION_ITEM.format(
                book=e(item.book.title),
                author=display_name(item.author),
                reports=item.reports,
                reasons=reasons,
                status=texts.MODERATION_STATUS[review.status],
                text=e(review.text),
            ),
        ),
        kb.as_markup(),
    )
