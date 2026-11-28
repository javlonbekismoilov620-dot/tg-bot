"""Qoidaviy tavsiyachi: API kalitisiz ham ishlaydi va AI ishlamay qolganda zaxira bo‘ladi.

Har bir kitobga javoblar va profilga moslik bo‘yicha ball beriladi; sabablar shu moslik
signallaridan o‘zbek tilida yig‘iladi (faqat haqiqiy signallar — o‘ylab topilgan da’volar yo‘q).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from marifa.core.enums import ReadingInterest
from marifa.core.text_search import normalize
from marifa.services.recommender.types import (
    Answers,
    Candidate,
    Length,
    Mood,
    Pick,
    ReaderProfile,
    Topic,
    Want,
)

WANT_CATEGORIES: dict[Want, frozenset[str]] = {
    Want.FICTION: frozenset({"Badiiy adabiyot", "O‘zbek adabiyoti", "Jahon adabiyoti", "Bolalar adabiyoti"}),
    Want.KNOWLEDGE: frozenset({"Ilm-fan", "Tarix", "Falsafa", "Psixologiya"}),
    Want.GROWTH: frozenset({"Shaxsiy rivojlanish", "Psixologiya", "Biznes"}),
}  # fmt: skip

INTEREST_CATEGORIES: dict[str, frozenset[str]] = {
    ReadingInterest.KNOWLEDGE: frozenset({"Ilm-fan", "Tarix", "Falsafa"}),
    ReadingInterest.SELF_GROWTH: frozenset({"Shaxsiy rivojlanish", "Psixologiya"}),
    ReadingInterest.RELAX: frozenset({"Badiiy adabiyot", "Jahon adabiyoti", "Bolalar adabiyoti"}),
    ReadingInterest.CAREER: frozenset({"Biznes", "Shaxsiy rivojlanish"}),
    ReadingInterest.INSPIRATION: frozenset({"Badiiy adabiyot", "Shaxsiy rivojlanish"}),
    ReadingInterest.SPIRITUAL: frozenset({"Diniy-ma’rifiy adabiyot", "Falsafa"}),
}

TOPIC_KEYWORDS: dict[Topic, tuple[str, ...]] = {
    Topic.LOVE: ("muhabbat", "oila", "ona"),
    Topic.HISTORY: ("tarix",),
    Topic.PSYCHE: ("psixolog", "ruhiyat", "vijdon", "tafakkur"),
    # «boy$» — faqat butun so‘z: «bo‘yicha» (→ boyicha) pul haqida emas.
    Topic.MONEY: ("moliya", "pul", "biznes", "boy$", "boylik", "boyib", "tejamkor", "daromad"),
    Topic.SCIENCE: ("koinot", "fizika", "evolyutsiya", "ilm", "matematika", "biologiya"),
}

MOOD_KEYWORDS: dict[Mood, tuple[str, ...]] = {
    Mood.LIGHT: ("hajv", "ertak", "qissa", "bolalar", "dostlik"),
    Mood.DEEP: ("falsafiy", "psixologik", "klassika", "tarix", "mano"),
    Mood.ADVENTURE: ("sarguzasht", "fantastika", "sehr", "qasos", "urush"),
    Mood.UPLIFTING: ("orzu", "iroda", "odatlar", "mano", "ilhom", "samaradorlik"),
}

TOPIC_PHRASES = {
    Topic.LOVE: "muhabbat va oila",
    Topic.HISTORY: "tarix va taqdir",
    Topic.PSYCHE: "inson ruhiyati",
    Topic.MONEY: "pul va muvaffaqiyat",
    Topic.SCIENCE: "ilm va koinot",
}
MOOD_PHRASES = {
    Mood.LIGHT: "yengil va iliq kayfiyatga mos",
    Mood.DEEP: "chuqur o‘ylantiradi",
    Mood.ADVENTURE: "hayajonli va sarguzashtli",
    Mood.UPLIFTING: "ruhlantiradi va kuch beradi",
}
INTEREST_PHRASES = {
    ReadingInterest.KNOWLEDGE: "bilim olish",
    ReadingInterest.SELF_GROWTH: "o‘zini rivojlantirish",
    ReadingInterest.RELAX: "dam olish",
    ReadingInterest.CAREER: "kasbiy o‘sish",
    ReadingInterest.INSPIRATION: "ilhom",
    ReadingInterest.SPIRITUAL: "ma’naviy yuksalish",
}

LENGTH_RANGES = {Length.SHORT: (0, 200), Length.MEDIUM: (200, 450), Length.LONG: (450, 100_000)}


@dataclass(frozen=True, slots=True)
class Scored:
    candidate: Candidate
    score: float
    reasons: tuple[str, ...]


def _has_any(words: Sequence[str], keywords: Sequence[str]) -> bool:
    """So‘z boshidan moslik: «ona» → «onasi» mos, lekin «zamonaviy» emas (yolg‘on sabab bo‘lmasin).

    `$` bilan tugagan kalit so‘z faqat butun so‘zga mos keladi.
    """
    for keyword in keywords:
        if keyword.endswith("$"):
            if keyword[:-1] in words:
                return True
        elif any(word.startswith(keyword) for word in words):
            return True
    return False


def score(candidate: Candidate, profile: ReaderProfile, answers: Answers) -> Scored:
    text = (candidate.search_text + " " + normalize(candidate.description or "")).split()
    points = 0.0
    reasons: list[str] = []
    categories = set(candidate.categories)

    if answers.category_id is not None:
        if answers.category_id in candidate.category_ids:
            points += 5
            if profile.category_name:
                reasons.append(f"siz tanlagan «{profile.category_name}» janrida")
        else:
            points -= 4
    if answers.want is not Want.ANY and categories & WANT_CATEGORIES[answers.want]:
        points += 3
    if answers.topic is not Topic.ANY and _has_any(text, TOPIC_KEYWORDS[answers.topic]):
        points += 3
        reasons.append(f"«{TOPIC_PHRASES[answers.topic]}» mavzusiga yaqin")
    if answers.topic_text:
        tokens = [t for t in normalize(answers.topic_text).split() if len(t) >= 4]
        if tokens and _has_any(text, tokens):
            points += 3
            reasons.append("siz yozgan mavzuga mos")
    if answers.mood is not Mood.ANY and _has_any(text, MOOD_KEYWORDS[answers.mood]):
        points += 2
        reasons.append(MOOD_PHRASES[answers.mood])
    if answers.length is not Length.ANY and candidate.page_count:
        low, high = LENGTH_RANGES[answers.length]
        points += 1.5 if low <= candidate.page_count < high else -1.5

    if set(candidate.category_ids) & set(profile.favorite_category_ids):
        points += 2
        if not any("janrida" in r for r in reasons):
            reasons.append("sevimli janrlaringizdan")
    for interest in profile.interests:
        if categories & INTEREST_CATEGORIES.get(interest, frozenset()):
            points += 1
            phrase = INTEREST_PHRASES.get(interest)  # type: ignore[call-overload]
            if phrase and len(reasons) < 3:
                reasons.append(f"«{phrase}» qiziqishingizga javob beradi")
            break
    if candidate.rating_count and candidate.rating_avg and candidate.rating_avg >= 4:
        points += 1
        avg = f"{candidate.rating_avg:.1f}".replace(".", ",")
        reasons.append(f"kitobxonlar yuqori baholagan (⭐ {avg})")
    return Scored(candidate=candidate, score=points, reasons=tuple(reasons))


def reason_text(scored: Scored) -> str:
    parts = list(dict.fromkeys(scored.reasons))[:3]
    if not parts:
        parts = ["katalogimizdagi e’tiborga molik asar"]
    sentence = ", ".join(parts)
    # Birinchi harf katta («…» qo‘shtirnog‘idan keyingisi ham).
    first = next((i for i, char in enumerate(sentence) if char.isalpha()), 0)
    return sentence[:first] + sentence[first].upper() + sentence[first + 1 :] + "."


def rank(candidates: Sequence[Candidate], profile: ReaderProfile, answers: Answers) -> list[Scored]:
    scored = [score(c, profile, answers) for c in candidates]
    scored.sort(key=lambda s: (-s.score, s.candidate.title))
    return scored


def diversify(scored: Sequence[Scored], limit: int) -> list[Scored]:
    """Bir muallifdan ko‘pi bilan bitta kitob."""
    chosen: list[Scored] = []
    seen_authors: set[int] = set()
    for item in scored:
        if seen_authors & set(item.candidate.author_ids):
            continue
        chosen.append(item)
        seen_authors |= set(item.candidate.author_ids)
        if len(chosen) >= limit:
            break
    return chosen


class RuleBasedRecommender:
    name = "rules"
    model: str | None = None

    async def recommend(
        self,
        profile: ReaderProfile,
        answers: Answers,
        candidates: Sequence[Candidate],
        *,
        limit: int,
    ) -> list[Pick]:
        best = diversify(rank(candidates, profile, answers), limit)
        return [Pick(book_id=s.candidate.book_id, reason=reason_text(s)) for s in best]
