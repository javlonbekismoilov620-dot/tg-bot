"""Inline tugmalar uchun tiplangan callback ma’lumotlari (64 baytdan oshmaydi)."""

from __future__ import annotations

from enum import StrEnum

from aiogram.filters.callback_data import CallbackData


class Section(StrEnum):
    HOME = "home"
    LIBRARY = "library"
    SEARCH = "search"
    RECOMMEND = "recommend"
    GOALS = "goals"
    COINS = "coins"
    ACHIEVEMENTS = "achievements"
    PROFILE = "profile"
    STATS = "stats"
    READERS = "readers"
    SETTINGS = "settings"


class NavCb(CallbackData, prefix="nav"):
    to: Section


class OnbCb(CallbackData, prefix="onb"):
    act: str
    val: str = ""


class SetCb(CallbackData, prefix="set"):
    act: str
    val: str = ""


class CoinCb(CallbackData, prefix="coin"):
    act: str
    v: str = ""


class GoalCb(CallbackData, prefix="gl"):
    """Marralarim: qo‘shish, o‘chirish, kunlik vazifalar va maqsad tanlash oqimi."""

    act: str
    val: str = ""


class AdminCb(CallbackData, prefix="adm"):
    act: str


class LibCb(CallbackData, prefix="lib"):
    """Kutubxona ro‘yxatlari: `home`, `cat` (id — janr), `new`, `pop`, `trend`, `authors`."""

    v: str
    id: int = 0
    p: int = 0


class BookCb(CallbackData, prefix="bk"):
    """Kitob kartochkasi. `o` — qayerdan ochilgani (orqaga qaytish uchun, `nav.Origin`)."""

    id: int
    o: str = ""


class AuthorCb(CallbackData, prefix="au"):
    id: int
    o: str = ""


class SearchCb(CallbackData, prefix="sr"):
    """Saqlangan qidiruv natijalari sahifasi (`search_queries.id`)."""

    id: int
    p: int = 0


class ShelfCb(CallbackData, prefix="sh"):
    """Kitob kartochkasidagi javon amallari. `o` — kartochka qayerdan ochilgani."""

    a: str
    b: int
    v: str = ""
    o: str = ""


class LogCb(CallbackData, prefix="lg"):
    """O‘qish qaydi: `pick` (kitob tanlash), `start`, `pg` (sahifa), `min` (daqiqa)."""

    a: str
    b: int = 0
    v: str = ""
    o: str = ""


class StatsCb(CallbackData, prefix="st"):
    r: str = "week"


class CommCb(CallbackData, prefix="cm"):
    """Kitobxonlar bo‘limi: `home`, `lb` (v=metric, p=period), `user` (id), `invite`, `clubs`,
    `club` (id), `club_join` (id), `marathons`, `mar` (id), `mar_join` (id)."""

    a: str
    id: int = 0
    v: str = ""
    p: str = ""


class RevCb(CallbackData, prefix="rv"):
    """Sharhlar: `list` (b, p), `write` (b), `del` (b), `vote` (id), `rep` (id), `repr` (id, v=sabab)."""

    a: str
    b: int = 0
    id: int = 0
    p: int = 0
    v: str = ""
    o: str = ""


class QuizCb(CallbackData, prefix="qz"):
    """Viktorina: `home`, `start` (k), `ans` (k, i — savol raqami, v — variant), `next` (k)."""

    a: str
    k: str = "daily"
    i: int = 0
    v: int = 0


class RecCb(CallbackData, prefix="rc"):
    """Kitob tavsiyasi: `home`, `q` (savollar — s: javob kodlari, c: janr; −1 — hali tanlanmagan),
    `tx` (mavzuni o‘zi yozadi), `show` (id — saqlangan tavsiya), `more` (id), `daily` (kun kitobi)."""

    a: str
    s: str = ""
    c: int = -1
    id: int = 0


class ModCb(CallbackData, prefix="md"):
    a: str
    id: int = 0


class Act(StrEnum):
    """Onboarding va sozlamalardagi umumiy harakatlar."""

    BEGIN = "begin"
    RESUME = "resume"
    INTRO_NEXT = "intro"
    KEEP_NAME = "keep"
    INTEREST = "int"
    INTERESTS_DONE = "int_ok"
    GENRE = "gen"
    GENRES_DONE = "gen_ok"
    GOAL_PRESET = "goal"
    GOAL_CUSTOM = "goal_c"
    GOAL_SKIP = "goal_skip"
    GOAL_REMOVE = "goal_rm"
    PERIOD = "per"
    UNIT = "unit"
    PRIVACY = "priv"
    BACK = "back"
    # faqat sozlamalarda:
    NAME = "name"
    INTERESTS = "ints"
    GENRES = "gens"
    GOAL = "goals"
    TOGGLE_PUBLIC = "pub"
    TOGGLE_LEADERBOARD = "lb"
    DELETE = "del"
    DELETE_CONFIRM = "del_ok"
    CANCEL = "cancel"
    REMINDER = "rem"
    REMINDER_SET = "rem_set"
