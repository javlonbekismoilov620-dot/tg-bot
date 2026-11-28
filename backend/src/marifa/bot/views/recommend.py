"""🧠 Kitob tavsiyasi ekranlari va savollar holatining ixcham kodlanishi.

Javoblar callback ichida saqlanadi (`RecCb.s`, `RecCb.c`), shuning uchun tugmalar bot qayta ishga
tushganda ham ishlayveradi va FSM’ga bog‘liq emas. Faqat erkin yozilgan mavzu FSM ma’lumotida.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from marifa.bot import texts
from marifa.bot.callbacks import BookCb, RecCb
from marifa.bot.keyboards.common import builder, button, home_only, nav_row
from marifa.bot.nav import Origin, OriginKind
from marifa.bot.views.format import e
from marifa.bot.views.library import _short, authors_line
from marifa.bot.views.screens import Screen
from marifa.core.economy import RECOMMENDED_BOOK_COINS, RECOMMENDED_BOOK_XP
from marifa.db.models import Category
from marifa.services.recommender import Answers, Length, Mood, Result, Topic, Want
from marifa.services.recommender.service import RECOMMENDATION_BONUS_WINDOW

ANY = "a"
OWN_TOPIC = "x"

WANT_CODES = {"f": Want.FICTION, "k": Want.KNOWLEDGE, "g": Want.GROWTH, ANY: Want.ANY}
TOPIC_CODES = {
    "l": Topic.LOVE,
    "h": Topic.HISTORY,
    "p": Topic.PSYCHE,
    "m": Topic.MONEY,
    "s": Topic.SCIENCE,
    OWN_TOPIC: Topic.ANY,  # erkin matn — `Answers.topic_text`
    ANY: Topic.ANY,
}
LENGTH_CODES = {"s": Length.SHORT, "m": Length.MEDIUM, "l": Length.LONG, ANY: Length.ANY}
MOOD_CODES = {
    "l": Mood.LIGHT,
    "d": Mood.DEEP,
    "v": Mood.ADVENTURE,
    "u": Mood.UPLIFTING,
    ANY: Mood.ANY,
}
_POSITIONS = (WANT_CODES, TOPIC_CODES, LENGTH_CODES, MOOD_CODES)

STEPS = 5


@dataclass(frozen=True, slots=True)
class Progress:
    """Savollar holati: `codes` — istak, mavzu, hajm, kayfiyat; `category` — −1 hali tanlanmagan."""

    codes: str = ""
    category: int = -1

    @classmethod
    def from_cb(cls, cb: RecCb) -> Progress:
        progress = cls(cb.s, cb.c)
        return progress if progress.valid else cls()

    @property
    def valid(self) -> bool:
        if len(self.codes) > len(_POSITIONS) or self.category < -1:
            return False
        if len(self.codes) >= 2 and self.category < 0:
            return False
        return all(code in table for code, table in zip(self.codes, _POSITIONS, strict=False))

    @property
    def step(self) -> int:
        """1–5 — navbatdagi savol, 6 — hammasiga javob berilgan."""
        if not self.codes:
            return 1
        if len(self.codes) == 1:
            return 2 if self.category < 0 else 3
        return len(self.codes) + 2

    @property
    def complete(self) -> bool:
        return self.step > STEPS

    @property
    def own_topic(self) -> bool:
        return len(self.codes) >= 2 and self.codes[1] == OWN_TOPIC

    def add(self, code: str) -> Progress:
        return Progress(self.codes + code, self.category)

    def with_category(self, category_id: int) -> Progress:
        return Progress(self.codes, category_id)

    def back(self) -> Progress:
        match self.step:
            case 2:
                return Progress()
            case 3:
                return Progress(self.codes, -1)
            case _:
                return Progress(self.codes[:-1], self.category)

    def cb(self) -> RecCb:
        return RecCb(a="q", s=self.codes, c=self.category)

    def answers(self, topic_text: str | None = None) -> Answers:
        want, topic, length, mood = (self.codes + ANY * 4)[:4]
        return Answers(
            want=WANT_CODES[want],
            category_id=self.category if self.category > 0 else None,
            topic=TOPIC_CODES[topic],
            topic_text=topic_text if topic == OWN_TOPIC else None,
            length=LENGTH_CODES[length],
            mood=MOOD_CODES[mood],
        )


def _bonus() -> str:
    return texts.REC_BONUS.format(
        days=RECOMMENDATION_BONUS_WINDOW.days, coins=RECOMMENDED_BOOK_COINS, xp=RECOMMENDED_BOOK_XP
    )


def home(*, ai_enabled: bool, last_request_id: int | None) -> Screen:
    text = texts.REC_INTRO.format(
        provider=texts.REC_PROVIDER_AI if ai_enabled else texts.REC_PROVIDER_RULES,
        bonus=_bonus(),
    )
    kb = builder()
    kb.row(button(texts.BTN_REC_START, Progress().cb()))
    kb.row(button(texts.BTN_REC_DAILY, RecCb(a="daily")))
    if last_request_id is not None:
        kb.row(button(texts.BTN_REC_LAST, RecCb(a="show", id=last_request_id)))
    kb.row(*nav_row())
    return Screen(text, kb.as_markup())


def _options_screen(progress: Progress, question: str, options: dict[str, str]) -> Screen:
    kb = builder()
    for code, label in options.items():
        kb.row(button(label, progress.add(code).cb()))
    if progress.step == 3:
        kb.row(
            button(texts.BTN_REC_OWN_TOPIC, RecCb(a="tx", s=progress.codes, c=progress.category))
        )
    kb.row(button(texts.BTN_ANY, progress.add(ANY).cb()))
    kb.row(*nav_row(_back(progress)))
    return Screen(texts.REC_STEP.format(step=progress.step, question=question), kb.as_markup())


def _back(progress: Progress) -> RecCb:
    return RecCb(a="home") if progress.step == 1 else progress.back().cb()


def question(
    progress: Progress, categories: Sequence[Category], favorites: Collection[int]
) -> Screen:
    match progress.step:
        case 1:
            return _options_screen(progress, texts.REC_Q_WANT, texts.REC_WANT_OPTIONS)
        case 2:
            return genre_question(progress, categories, favorites)
        case 3:
            return _options_screen(progress, texts.REC_Q_TOPIC, texts.REC_TOPIC_OPTIONS)
        case 4:
            return _options_screen(progress, texts.REC_Q_LENGTH, texts.REC_LENGTH_OPTIONS)
        case _:
            return _options_screen(progress, texts.REC_Q_MOOD, texts.REC_MOOD_OPTIONS)


def genre_question(
    progress: Progress, categories: Sequence[Category], favorites: Collection[int]
) -> Screen:
    kb = builder()
    for category in categories:
        star = "⭐ " if category.id in favorites else ""
        label = f"{star}{category.emoji or ''} {category.name}".strip()
        kb.button(text=label, callback_data=progress.with_category(category.id).cb())
    kb.adjust(2)
    kb.row(button(texts.BTN_ANY, progress.with_category(0).cb()))
    kb.row(*nav_row(_back(progress)))
    return Screen(
        texts.REC_STEP.format(step=progress.step, question=texts.REC_Q_GENRE), kb.as_markup()
    )


def topic_prompt(progress: Progress) -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_ANY, progress.add(ANY).cb()))
    kb.row(*nav_row(progress.cb()))
    return Screen(texts.REC_TOPIC_PROMPT, kb.as_markup())


def loading() -> Screen:
    return Screen(texts.REC_LOADING)


def _note(result: Result) -> str:
    if result.by_ai:
        return texts.REC_NOTE_AI
    match result.request.fallback_reason:
        case None:
            return texts.REC_NOTE_RULES
        case "daily_limit":
            return texts.REC_NOTE_LIMIT
        case _:
            return texts.REC_NOTE_FALLBACK


def results(result: Result) -> Screen:
    request_id = result.request.id
    if not result.items:
        kb = builder()
        kb.row(button(texts.BTN_REC_RESTART, Progress().cb()))
        kb.row(*nav_row(RecCb(a="home")))
        return Screen(texts.REC_EMPTY, kb.as_markup())

    lines = []
    for n, item in enumerate(result.items, start=1):
        authors = authors_line(item.book)
        lines.append(
            texts.REC_ITEM.format(
                n=n,
                title=e(item.book.title),
                authors=f" — {e(authors)}" if authors else "",
                reason=e(item.reason),
            )
        )
    text = texts.REC_RESULT.format(items="\n\n".join(lines), note=_note(result), bonus=_bonus())

    origin = Origin(OriginKind.REC, request_id)
    kb = builder()
    for n, item in enumerate(result.items, start=1):
        cb = BookCb(id=item.book.id, o=origin.encode())
        kb.row(button(_short(f"{n}. {item.book.title}"), cb))
    kb.row(
        button(texts.BTN_REC_MORE, RecCb(a="more", id=request_id)),
        button(texts.BTN_REC_RESTART, Progress().cb()),
    )
    kb.row(*nav_row(RecCb(a="home")))
    return Screen(text, kb.as_markup())


def not_found() -> Screen:
    return Screen(texts.REC_NOT_FOUND, home_only())
