"""Bot ekranlari: har bir funksiya matn va klaviaturani qaytaradi (sof funksiyalar)."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions, WebAppInfo

from marifa.bot import texts
from marifa.bot.callbacks import Act, AdminCb, CoinCb, NavCb, OnbCb, Section, SetCb
from marifa.bot.keyboards import pickers
from marifa.bot.keyboards.common import MakeCb, builder, button, home_only, nav_row, single
from marifa.bot.views.format import (
    e,
    format_number,
    genres_text,
    goal_or_empty,
    goal_text,
    interests_text,
    privacy_line,
    progress_bar,
    signed,
    step_header,
)
from marifa.core.catalog import MAX_FAVORITE_CATEGORIES, MIN_FAVORITE_CATEGORIES
from marifa.core.economy import DAILY_EARN_CAP, EARNING_RULES
from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit, OnboardingStep
from marifa.core.goals import TARGET_LIMITS
from marifa.core.levels import level_for_xp
from marifa.core.shop import decorated_name
from marifa.core.timeutils import format_uz_date, format_uz_short, part_of_day
from marifa.db.models import Category, CoinTransaction, ReadingGoal, User
from marifa.services.reading_stats import GoalProgress, Totals
from marifa.services.stats import PlatformStats


@dataclass(frozen=True, slots=True)
class Screen:
    text: str
    markup: InlineKeyboardMarkup | None = None
    #: Matn ustida katta rasm sifatida ko‘rsatiladigan havola (masalan, kitob muqovasi).
    #: Xabar matnli bo‘lib qoladi, shuning uchun navigatsiyada tahrirlanaveradi.
    preview_url: str | None = None

    @property
    def link_preview(self) -> LinkPreviewOptions | None:
        if self.preview_url is None:
            return None
        return LinkPreviewOptions(
            url=self.preview_url, prefer_large_media=True, show_above_text=True
        )


def onb_cb(act: Act, val: str = "") -> OnbCb:
    return OnbCb(act=act.value, val=val)


def set_cb(act: Act, val: str = "") -> SetCb:
    return SetCb(act=act.value, val=val)


# ───────────────────────────── Onboarding ─────────────────────────────


def welcome(name: str) -> Screen:
    return Screen(
        texts.fmt(texts.WELCOME, name=e(name)),
        single(texts.BTN_BEGIN, onb_cb(Act.BEGIN)),
    )


def intro() -> Screen:
    return Screen(texts.fmt(texts.INTRO), single(texts.BTN_NEXT, onb_cb(Act.INTRO_NEXT)))


def ask_name(suggested: str | None) -> Screen:
    header = step_header(OnboardingStep.NAME)
    kb = builder()
    if suggested:
        short = suggested if len(suggested) <= 20 else suggested[:19] + "…"
        kb.row(button(texts.BTN_KEEP_NAME.format(name=short), onb_cb(Act.KEEP_NAME)))
        text = texts.ASK_NAME.format(header=header, tg_name=e(suggested))
    else:
        text = texts.ASK_NAME_TYPE.format(header=header)
    kb.row(*nav_row(onb_cb(Act.BACK, "intro"), home=False))
    return Screen(text, kb.as_markup())


def ask_interests(selected: Collection[str]) -> Screen:
    return Screen(
        texts.ASK_INTERESTS.format(header=step_header(OnboardingStep.INTERESTS)),
        pickers.interests_keyboard(
            selected, onb_cb, done_label=texts.BTN_NEXT, back=onb_cb(Act.BACK, "name")
        ),
    )


def ask_genres(categories: Sequence[Category], selected: Collection[int]) -> Screen:
    return Screen(
        texts.ASK_GENRES.format(
            header=step_header(OnboardingStep.GENRES),
            min=MIN_FAVORITE_CATEGORIES,
            max=MAX_FAVORITE_CATEGORIES,
            count=len(selected),
        ),
        pickers.genres_keyboard(
            categories,
            selected,
            onb_cb,
            done_label=texts.BTN_NEXT,
            back=onb_cb(Act.BACK, "interests"),
        ),
    )


def ask_goal() -> Screen:
    return Screen(
        texts.ASK_GOAL.format(header=step_header(OnboardingStep.GOAL)),
        pickers.goal_keyboard(
            onb_cb, back=onb_cb(Act.BACK, "genres"), allow_skip=True, allow_remove=False
        ),
    )


def ask_goal_period(factory: MakeCb) -> Screen:
    return Screen(
        texts.ASK_GOAL_PERIOD,
        pickers.period_keyboard(factory, back=factory(Act.BACK, "goal")),
    )


def ask_goal_unit(factory: MakeCb, period: GoalPeriod | None = None) -> Screen:
    return Screen(
        texts.ASK_GOAL_UNIT,
        pickers.unit_keyboard(factory, back=factory(Act.BACK, "goal_period"), period=period),
    )


_TARGET_EXAMPLES: dict[tuple[GoalPeriod, GoalUnit], int] = {
    (GoalPeriod.DAY, GoalUnit.PAGES): 20,
    (GoalPeriod.WEEK, GoalUnit.BOOKS): 1,
    (GoalPeriod.MONTH, GoalUnit.BOOKS): 3,
    (GoalPeriod.YEAR, GoalUnit.BOOKS): 20,
    (GoalPeriod.WEEK, GoalUnit.PAGES): 150,
    (GoalPeriod.MONTH, GoalUnit.PAGES): 600,
    (GoalPeriod.YEAR, GoalUnit.PAGES): 6000,
}


def ask_goal_target(factory: MakeCb, period: GoalPeriod, unit: GoalUnit) -> Screen:
    low, high = TARGET_LIMITS[(period, unit)]
    question = f"{texts.PERIOD_QUESTION_PREFIX[period]} {texts.UNIT_QUESTION_SUFFIX[unit]}"
    return Screen(
        texts.ASK_GOAL_TARGET.format(
            question=question,
            low=format_number(low),
            high=format_number(high),
            example=_TARGET_EXAMPLES[(period, unit)],
        ),
        pickers.back_keyboard(factory(Act.BACK, "goal_unit")),
    )


def ask_privacy() -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_PRIVACY_PUBLIC, onb_cb(Act.PRIVACY, "public")))
    kb.row(button(texts.BTN_PRIVACY_PRIVATE, onb_cb(Act.PRIVACY, "private")))
    kb.row(*nav_row(onb_cb(Act.BACK, "goal"), home=False))
    return Screen(
        texts.ASK_PRIVACY.format(header=step_header(OnboardingStep.PRIVACY)), kb.as_markup()
    )


def onboarding_done(
    user: User, goal: ReadingGoal | None, categories: Sequence[Category], bonus: int
) -> Screen:
    text = texts.fmt(
        texts.ONBOARDING_DONE,
        name=e(user.name),
        goal=goal_or_empty(goal),
        genres=genres_text(categories),
        privacy=privacy_line(user.is_profile_public),
        bonus=texts.ONBOARDING_BONUS.format(amount=bonus) if bonus else "",
    )
    return Screen(text, single(texts.BTN_TO_MENU, NavCb(to=Section.HOME)))


def not_onboarded() -> Screen:
    return Screen(texts.NOT_ONBOARDED, single(texts.BTN_RESUME_ONBOARDING, onb_cb(Act.RESUME)))


# ───────────────────────────── Bosh menyu ─────────────────────────────

MENU_LAYOUT: tuple[tuple[tuple[str, Section], ...], ...] = (
    ((texts.MENU_LIBRARY, Section.LIBRARY), (texts.MENU_SEARCH, Section.SEARCH)),
    ((texts.MENU_RECOMMEND, Section.RECOMMEND),),
    ((texts.MENU_GOALS, Section.GOALS), (texts.MENU_COINS, Section.COINS)),
    ((texts.MENU_ACHIEVEMENTS, Section.ACHIEVEMENTS), (texts.MENU_PROFILE, Section.PROFILE)),
    ((texts.MENU_STATS, Section.STATS), (texts.MENU_READERS, Section.READERS)),
    ((texts.MENU_SETTINGS, Section.SETTINGS),),
)

SECTION_TITLES: dict[Section, str] = {
    section: label for row in MENU_LAYOUT for label, section in row
}


def goal_with_progress(progress: GoalProgress) -> str:
    goal = progress.goal
    return texts.GOAL_WITH_PROGRESS.format(
        goal=goal_text(goal.period, goal.unit, goal.target),
        current=format_number(progress.current),
        target=format_number(progress.target),
    )


def main_menu(
    user: User,
    progress: GoalProgress | None,
    now: datetime,
    tz: ZoneInfo,
    extra: str = "",
    *,
    miniapp_url: str | None = None,
) -> Screen:
    level = level_for_xp(user.xp).level
    goal_line = (
        texts.MAIN_MENU_GOAL_LINE.format(goal=goal_with_progress(progress)) if progress else ""
    ) + extra
    text = texts.MAIN_MENU.format(
        greeting=texts.GREETINGS[part_of_day(now, tz)],
        name=e(user.name),
        coins=format_number(user.coin_balance),
        level=f"{level.emoji} {level.title}",
        goal_line=goal_line,
    )
    kb = builder()
    if miniapp_url:
        kb.row(InlineKeyboardButton(text=texts.BTN_OPEN_APP, web_app=WebAppInfo(url=miniapp_url)))
    for row in MENU_LAYOUT:
        kb.row(*(button(label, NavCb(to=section)) for label, section in row))
    return Screen(text, kb.as_markup())


def upcoming(section: Section) -> Screen:
    features = "\n".join(f"• {item}" for item in texts.UPCOMING_FEATURES[section.value])
    title = f"<b>{SECTION_TITLES[section]}</b>"
    return Screen(texts.UPCOMING.format(title=title, features=features), home_only())


# ───────────────────────────── Profil ─────────────────────────────


def profile(
    user: User,
    goal_progress: GoalProgress | None,
    categories: Sequence[Category],
    tz: ZoneInfo,
    *,
    totals: Totals,
    streak: int,
    achievements: tuple[int, int] = (0, 0),
) -> Screen:
    progress = level_for_xp(user.xp)
    if progress.next_level is None:
        next_level = texts.PROFILE_MAX_LEVEL
    else:
        next_level = texts.PROFILE_NEXT_LEVEL.format(
            xp=format_number(progress.next_level.min_xp - progress.xp)
        )
    text = texts.PROFILE.format(
        name=e(decorated_name(user.name, user.profile_frame, user.profile_badge)),
        username=f"\n@{e(user.username)}" if user.username else "",
        level_emoji=progress.level.emoji,
        level_title=progress.level.title,
        level_number=progress.level.number,
        bar=progress_bar(progress.percent_to_next),
        xp=format_number(progress.xp),
        next_level=next_level,
        coins=format_number(user.coin_balance),
        reading=texts.PROFILE_READING.format(
            books=format_number(totals.books_finished),
            pages=format_number(totals.pages),
            streak=streak,
        )
        + texts.PROFILE_ACHIEVEMENTS.format(unlocked=achievements[0], total=achievements[1]),
        goal=goal_with_progress(goal_progress) if goal_progress else texts.GOAL_NOT_SET,
        genres=genres_text(categories),
        interests=interests_text(user.interests),
        privacy=privacy_line(user.is_profile_public),
        joined=format_uz_date(user.created_at, tz),
    )
    kb = builder()
    kb.row(button(texts.BTN_EDIT_PROFILE, NavCb(to=Section.SETTINGS)))
    kb.row(*nav_row())
    return Screen(text, kb.as_markup())


# ───────────────────────────── Kitob tangalari ─────────────────────────────


def coins(user: User) -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_SHOP, CoinCb(act="shop")))
    kb.row(
        button(texts.BTN_COINS_HISTORY, CoinCb(act="history")),
        button(texts.BTN_COINS_RULES, CoinCb(act="rules")),
    )
    kb.row(*nav_row())
    return Screen(texts.COINS.format(balance=format_number(user.coin_balance)), kb.as_markup())


def coins_history(transactions: Sequence[CoinTransaction], tz: ZoneInfo, limit: int) -> Screen:
    if transactions:
        rows = "\n\n".join(
            texts.COINS_HISTORY_ROW.format(
                amount=signed(tx.amount),
                reason=_reason_label(tx),
                when=format_uz_short(tx.created_at, tz),
            )
            for tx in transactions
        )
        if len(transactions) >= limit:
            rows += texts.COINS_HISTORY_FOOTER.format(n=limit)
    else:
        rows = texts.COINS_HISTORY_EMPTY
    kb = builder()
    kb.row(*nav_row(NavCb(to=Section.COINS)))
    return Screen(texts.COINS_HISTORY.format(rows=rows), kb.as_markup())


def _reason_label(tx: CoinTransaction) -> str:
    try:
        label = texts.COIN_REASONS[CoinReason(tx.reason)]
    except ValueError:
        label = tx.reason
    if tx.reason == CoinReason.ADMIN_ADJUSTMENT and tx.description:
        label = f"{label}: {e(tx.description)}"
    return label


def coins_rules() -> Screen:
    active = "\n".join(
        f"• {texts.COIN_REASONS[rule.reason]} — "
        + (f"+{rule.amount} 🪙" if rule.amount else texts.RULE_AMOUNT_VARIES)
        for rule in EARNING_RULES
        if rule.active
    )
    upcoming_rules = "\n".join(
        f"• {texts.COIN_REASONS[rule.reason]}" for rule in EARNING_RULES if not rule.active
    )
    kb = builder()
    kb.row(*nav_row(NavCb(to=Section.COINS)))
    return Screen(
        texts.fmt(
            texts.COINS_RULES,
            active=active,
            upcoming=texts.COINS_RULES_UPCOMING.format(items=upcoming_rules)
            if upcoming_rules
            else "",
            cap=DAILY_EARN_CAP,
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Sozlamalar ─────────────────────────────


def settings(user: User, active_goals: int, genres_count: int) -> Screen:
    reminder = user.reminder_time.strftime("%H:%M") if user.reminder_time else None
    text = texts.SETTINGS.format(
        name=e(user.name),
        goals=texts.SETTINGS_GOALS_LINE.format(count=active_goals),
        reminder=texts.SETTINGS_REMINDER_LINE.format(value=reminder or texts.OFF),
        genres_count=genres_count,
        interests_count=len(user.interests),
        privacy=privacy_line(user.is_profile_public),
        leaderboard=texts.YES if user.show_in_leaderboard else texts.NO,
    )
    kb = builder()
    kb.row(
        button(texts.BTN_SET_NAME, set_cb(Act.NAME)),
        button(texts.BTN_SET_INTERESTS, set_cb(Act.INTERESTS)),
    )
    kb.row(
        button(texts.BTN_SET_GENRES, set_cb(Act.GENRES)),
        button(texts.BTN_SET_GOAL, NavCb(to=Section.GOALS)),
    )
    kb.row(
        button(
            texts.BTN_SET_REMINDER_ON.format(time=reminder)
            if reminder
            else texts.BTN_SET_REMINDER_OFF,
            set_cb(Act.REMINDER),
        )
    )
    kb.row(
        button(
            texts.BTN_SET_PROFILE_PUBLIC
            if user.is_profile_public
            else texts.BTN_SET_PROFILE_PRIVATE,
            set_cb(Act.TOGGLE_PUBLIC),
        )
    )
    kb.row(
        button(
            texts.BTN_SET_LEADERBOARD_ON
            if user.show_in_leaderboard
            else texts.BTN_SET_LEADERBOARD_OFF,
            set_cb(Act.TOGGLE_LEADERBOARD),
        )
    )
    kb.row(button(texts.BTN_DELETE_ACCOUNT, set_cb(Act.DELETE)))
    kb.row(*nav_row())
    return Screen(text, kb.as_markup())


def settings_ask_name(current: str) -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_CANCEL, set_cb(Act.CANCEL)))
    return Screen(texts.SET_ASK_NAME.format(name=e(current)), kb.as_markup())


def settings_interests(selected: Collection[str]) -> Screen:
    return Screen(
        texts.SET_ASK_INTERESTS,
        pickers.interests_keyboard(
            selected, set_cb, done_label=texts.BTN_SAVE, back=set_cb(Act.CANCEL)
        ),
    )


def settings_genres(categories: Sequence[Category], selected: Collection[int]) -> Screen:
    return Screen(
        texts.SET_ASK_GENRES.format(
            min=MIN_FAVORITE_CATEGORIES, max=MAX_FAVORITE_CATEGORIES, count=len(selected)
        ),
        pickers.genres_keyboard(
            categories, selected, set_cb, done_label=texts.BTN_SAVE, back=set_cb(Act.CANCEL)
        ),
    )


def delete_confirm() -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_DELETE_NO, set_cb(Act.CANCEL)))
    kb.row(button(texts.BTN_DELETE_YES, set_cb(Act.DELETE_CONFIRM)))
    return Screen(texts.DELETE_CONFIRM, kb.as_markup())


# ───────────────────────────── Admin ─────────────────────────────


def admin_panel(stats: PlatformStats, now: datetime, tz: ZoneInfo) -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_REFRESH, AdminCb(act="refresh")))
    kb.row(*nav_row())
    return Screen(
        texts.ADMIN_PANEL.format(
            total=format_number(stats.total_users),
            onboarded=format_number(stats.onboarded_users),
            new_today=format_number(stats.new_today),
            active=format_number(stats.active_7d),
            blocked=format_number(stats.blocked_users),
            coins=format_number(stats.coins_issued),
            books=format_number(stats.books),
            authors=format_number(stats.authors),
            searches=format_number(stats.searches_7d),
            zero=format_number(stats.zero_result_7d),
            zero_queries=(
                texts.ADMIN_ZERO_QUERIES.format(
                    rows="\n".join(
                        texts.ADMIN_ZERO_ROW.format(query=e(q.normalized), times=q.times)
                        for q in stats.top_zero_queries
                    )
                )
                if stats.top_zero_queries
                else ""
            ),
            when=format_uz_short(now, tz),
        ),
        kb.as_markup(),
    )


def fallback() -> Screen:
    return Screen(texts.FALLBACK, home_only())
