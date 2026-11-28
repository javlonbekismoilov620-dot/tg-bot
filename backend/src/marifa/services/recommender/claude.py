"""Claude asosidagi tavsiyachi (Anthropic Python SDK).

Xavfsizlik va sifat:
* API kaliti faqat serverda (`.env`), klientga hech qachon uzatilmaydi.
* Model faqat bizning nomzodlar ro‘yxatidan tanlaydi — javob strukturali (Pydantic sxema),
  ro‘yxatda yo‘q `book_id` tashlab yuboriladi: model mavjud bo‘lmagan kitobni “to‘qiy olmaydi”.
* `refusal`, tarmoq xatosi, limit yoki yaroqsiz javob — `RecommenderUnavailable`; chaqiruvchi
  qoidaviy tavsiyachiga o‘tadi.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

import anthropic
from pydantic import BaseModel, Field

from marifa.core.text_search import uz_typography
from marifa.logging import get_logger
from marifa.services.recommender.types import (
    Answers,
    Candidate,
    Pick,
    ReaderProfile,
    RecommenderUnavailable,
)

log = get_logger(__name__)

SYSTEM_PROMPT = """\
You are the book recommendation engine of MARIFA, a reading platform for readers in Uzbekistan.

Choose books for one reader strictly from the candidate list you are given, using each book's exact `id`. Rank the books that fit the reader's answers best first. Prefer variety: avoid two books by the same author unless the reader clearly asked for one author.

For each chosen book write the reason in Uzbek, Latin script, in one or two short sentences addressed to the reader ("siz"). Connect the reason to what the reader asked for (genre, topic, mood, length, purpose) and to the facts in the candidate data. Use only facts present in the candidate data: do not invent plot details, awards, quotes, page counts or reviews. Use the Uzbek letters o‘ and g‘ with the ‘ character and the tutuq belgisi with ’.
"""

WANT_LABELS = {
    "fiction": "badiiy asar",
    "knowledge": "bilim beradigan kitob",
    "growth": "o‘zini rivojlantiradigan kitob",
}
TOPIC_LABELS = {
    "love": "muhabbat va oila",
    "history": "tarix va taqdir",
    "psyche": "inson ruhiyati",
    "money": "pul va muvaffaqiyat",
    "science": "ilm va koinot",
}
LENGTH_LABELS = {"short": "qisqa", "medium": "o‘rtacha", "long": "katta hajmli"}
MOOD_LABELS = {
    "light": "yengil va iliq",
    "deep": "o‘ylantiradigan",
    "adventure": "hayajonli, sarguzashtli",
    "uplifting": "ruhlantiruvchi",
}


class _AIPick(BaseModel):
    book_id: int = Field(description="Candidate id")
    reason: str = Field(description="Why this book fits the reader, in Uzbek")


class _AIOutput(BaseModel):
    recommendations: list[_AIPick]


def build_user_message(
    profile: ReaderProfile, answers: Answers, candidates: Sequence[Candidate], limit: int
) -> str:
    request = {
        "wants": WANT_LABELS.get(answers.want.value, "farqi yo‘q"),
        "genre": profile.category_name or "farqi yo‘q",
        "topic": answers.topic_text or TOPIC_LABELS.get(answers.topic.value, "farqi yo‘q"),
        "length": LENGTH_LABELS.get(answers.length.value, "farqi yo‘q"),
        "mood": MOOD_LABELS.get(answers.mood.value, "farqi yo‘q"),
    }
    reader = {
        "interests": list(profile.interests),
        "favorite_genres": list(profile.favorite_categories),
        "recently_finished": list(profile.recently_finished),
    }
    books = [
        {
            "id": c.book_id,
            "title": c.title,
            "authors": list(c.authors),
            "year": c.year,
            "pages": c.page_count,
            "genres": list(c.categories),
            "tags": list(c.tags),
            "description": c.description,
        }
        for c in candidates
    ]
    return (
        f"Recommend between 3 and {limit} books.\n\n"
        f"<reader_answers>\n{json.dumps(request, ensure_ascii=False)}\n</reader_answers>\n\n"
        f"<reader_profile>\n{json.dumps(reader, ensure_ascii=False)}\n</reader_profile>\n\n"
        f"<candidates>\n{json.dumps(books, ensure_ascii=False)}\n</candidates>"
    )


class ClaudeRecommender:
    name = "anthropic"

    def __init__(self, *, api_key: str, model: str, timeout: float) -> None:
        self.model = model
        # Bot foydalanuvchisi kutib turadi — qayta urinishlarni kamaytiramiz, qolganini qoidaviy bajaradi.
        self.client = anthropic.AsyncAnthropic(api_key=api_key, timeout=timeout, max_retries=1)

    async def recommend(
        self,
        profile: ReaderProfile,
        answers: Answers,
        candidates: Sequence[Candidate],
        *,
        limit: int,
    ) -> list[Pick]:
        try:
            response = await self.client.beta.messages.parse(
                model=self.model,
                max_tokens=16000,
                # Xavfsizlik klassifikatori rad etsa, server o‘zi mos zaxira modelga yo‘naltiradi.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={"effort": "medium"},
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": build_user_message(profile, answers, candidates, limit),
                    }
                ],
                output_format=_AIOutput,
            )
        except anthropic.RateLimitError as exc:
            raise RecommenderUnavailable("rate_limited") from exc
        except anthropic.APIStatusError as exc:
            log.warning("ai_status_error", status=exc.status_code, request_id=exc.request_id)
            raise RecommenderUnavailable(f"status_{exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise RecommenderUnavailable("connection") from exc

        if response.stop_reason == "refusal":
            raise RecommenderUnavailable("refusal")
        if response.stop_reason == "max_tokens" or response.parsed_output is None:
            raise RecommenderUnavailable("invalid_output")

        allowed = {c.book_id for c in candidates}
        picks: list[Pick] = []
        for item in response.parsed_output.recommendations:
            reason = uz_typography(" ".join(item.reason.split()))[:400]
            if item.book_id in allowed and reason and all(p.book_id != item.book_id for p in picks):
                picks.append(Pick(book_id=item.book_id, reason=reason))
        if not picks:
            raise RecommenderUnavailable("no_valid_picks")
        return picks[:limit]
