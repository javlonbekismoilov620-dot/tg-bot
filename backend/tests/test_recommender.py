"""AI kitob tavsiyachisi: provayder almashinuvi, zaxira, limitlar, bonus, bot va API.

Haqiqiy Claude API hech qachon chaqirilmaydi — soxta provayder va soxta mijoz ishlatiladi.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marifa.api.app import create_app
from marifa.bot import texts
from marifa.bot.callbacks import RecCb
from marifa.bot.views.recommend import Progress
from marifa.config import Settings
from marifa.core.enums import CoinReason
from marifa.core.timeutils import local_today, utcnow
from marifa.db.models import Category, ShelfStatus
from marifa.services import recommender, shelf
from marifa.services.recommender import (
    Answers,
    Mood,
    Pick,
    RecommenderUnavailable,
    Topic,
    Want,
)
from marifa.services.recommender.claude import ClaudeRecommender, _AIOutput, _AIPick
from marifa.services.recommender.rules import RuleBasedRecommender, diversify, rank, reason_text
from marifa.services.recommender.service import AI_CANDIDATES
from marifa.services.recommender.types import Candidate, ReaderProfile
from tests.telegram_harness import BotHarness
from tests.test_api import auth
from tests.test_bot_flows import UID, onboard
from tests.test_gamification import TZ, book_id, coins_for, finish, make_user


class FakeAI:
    """Soxta AI provayder: nomzodlarning birinchi `count` tasini tanlaydi yoki xato beradi."""

    name = "anthropic"
    model = "fake-model"

    def __init__(self, count: int = 3, error: str | None = None) -> None:
        self.count = count
        self.error = error
        self.calls: list[list[int]] = []

    async def recommend(
        self,
        profile: ReaderProfile,
        answers: Answers,
        candidates: Sequence[Candidate],
        *,
        limit: int,
    ) -> list[Pick]:
        self.calls.append([c.book_id for c in candidates])
        if self.error:
            raise RecommenderUnavailable(self.error)
        return [Pick(book_id=c.book_id, reason="AI sababi") for c in candidates[: self.count]]


def candidate(book_id: int, title: str, author_id: int, **extra: Any) -> Candidate:
    defaults: dict[str, Any] = {
        "authors": (f"Muallif {author_id}",),
        "author_ids": (author_id,),
        "year": None,
        "page_count": None,
        "category_ids": (),
        "categories": (),
        "tags": (),
        "description": None,
        "search_text": title.lower(),
    }
    defaults.update(extra)
    return Candidate(book_id=book_id, title=title, **defaults)


PROFILE = ReaderProfile(interests=(), favorite_category_ids=(), favorite_categories=())


async def category_id(session: AsyncSession, slug: str) -> int:
    return (await session.execute(select(Category.id).where(Category.slug == slug))).scalar_one()


# ───────────────────────────── Savollar holati (bot) ─────────────────────────────


def test_progress_steps_back_and_answers() -> None:
    start = Progress()
    assert start.step == 1 and not start.complete
    genre = start.add("k")
    assert genre.step == 2 and genre.back() == start
    topic = genre.with_category(5)
    assert topic.step == 3 and topic.back() == Progress("k", -1)
    length = topic.add("x")
    assert length.step == 4 and length.own_topic and length.back() == topic
    done = length.add("a").add("d")
    assert done.complete

    answers = done.answers("koinot")
    assert answers.want is Want.KNOWLEDGE and answers.category_id == 5
    assert answers.topic is Topic.ANY and answers.topic_text == "koinot"
    assert answers.mood is Mood.DEEP
    # “Farqi yo‘q” janr (0) — filtr yo‘q; erkin matn faqat “O‘zim yozaman” tanlanganda olinadi.
    assert Progress("kla", 0).answers("koinot").category_id is None
    assert Progress("kla", 0).answers("koinot").topic_text is None


@pytest.mark.parametrize(
    ("codes", "category"),
    [("z", -1), ("kl", -1), ("kzaa", 1), ("klaaa", 1), ("k", -7)],
)
def test_progress_rejects_tampered_callbacks(codes: str, category: int) -> None:
    assert Progress.from_cb(RecCb(a="q", s=codes, c=category)) == Progress()


def test_callback_fits_telegram_limit() -> None:
    assert len(RecCb(a="q", s="klad", c=2_000_000_000).pack().encode()) <= 64


# ───────────────────────────── Qoidaviy tavsiyachi ─────────────────────────────


def test_rules_reasons_come_from_real_signals() -> None:
    books = [
        candidate(1, "Kosmos", 1, tags=("koinot",), search_text="kosmos koinot ilm fan",
                  category_ids=(9,), categories=("Ilm-fan",), rating_avg=4.6, rating_count=3),
        candidate(2, "Roman", 2, search_text="roman"),
    ]  # fmt: skip
    profile = ReaderProfile(
        interests=(), favorite_category_ids=(), favorite_categories=(), category_name="Ilm-fan"
    )
    answers = Answers(category_id=9, topic=Topic.SCIENCE)
    best = rank(books, profile, answers)
    assert best[0].candidate.book_id == 1
    reason = reason_text(best[0])
    assert reason.startswith("Siz tanlagan «Ilm-fan» janrida")
    assert "ilm va koinot" in reason
    assert reason.endswith(".")
    # Signal bo‘lmasa — umumiy, lekin yolg‘on bo‘lmagan sabab.
    assert reason_text(best[1]) == "Katalogimizdagi e’tiborga molik asar."


def test_rules_diversify_one_book_per_author() -> None:
    books = [candidate(i, f"Kitob {i}", author_id=1 if i < 4 else i) for i in range(1, 8)]
    chosen = diversify(rank(books, PROFILE, Answers()), 5)
    authors = [c.candidate.author_ids for c in chosen]
    assert len(authors) == len(set(authors)) == 5


async def test_rule_based_provider_never_returns_unknown_books() -> None:
    books = [candidate(i, f"Kitob {i}", i) for i in range(1, 4)]
    picks = await RuleBasedRecommender().recommend(PROFILE, Answers(), books, limit=5)
    assert {p.book_id for p in picks} == {1, 2, 3}


# ───────────────────────────── Claude provayderi (soxta mijoz) ─────────────────────────────


class _FakeMessages:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.kwargs: dict[str, Any] = {}

    async def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        if self.error is not None:
            raise self.error
        return self.response


def claude_with(messages: _FakeMessages) -> ClaudeRecommender:
    provider = ClaudeRecommender(api_key="test-key", model="claude-opus-5-5", timeout=5)
    provider.client = SimpleNamespace(beta=SimpleNamespace(messages=messages))  # type: ignore[assignment]
    return provider


CANDIDATES = [candidate(1, "Kosmos", 1), candidate(2, "Sapiens", 2)]


async def test_claude_output_is_validated_against_candidates() -> None:
    output = _AIOutput(
        recommendations=[
            _AIPick(book_id=999, reason="Katalogda yo'q kitob"),
            _AIPick(book_id=1, reason="  Koinot   haqida o'ylashga undaydi  "),
            _AIPick(book_id=1, reason="Takror"),
            _AIPick(book_id=2, reason="Insoniyat tarixini qisqa ochib beradi"),
        ]
    )
    messages = _FakeMessages(SimpleNamespace(stop_reason="end_turn", parsed_output=output))
    picks = await claude_with(messages).recommend(PROFILE, Answers(), CANDIDATES, limit=5)

    assert [p.book_id for p in picks] == [1, 2]  # noma’lum va takroriy ID’lar tashlandi
    assert picks[0].reason == "Koinot haqida o‘ylashga undaydi"  # o‘zbek tipografiyasi
    kwargs = messages.kwargs
    assert kwargs["model"] == "claude-opus-5-5"
    assert kwargs["output_format"] is _AIOutput
    content = kwargs["messages"][0]["content"]
    assert "<candidates>" in content and "Sapiens" in content


@pytest.mark.parametrize(
    ("response", "error", "reason"),
    [
        (SimpleNamespace(stop_reason="refusal", parsed_output=None), None, "refusal"),
        (SimpleNamespace(stop_reason="max_tokens", parsed_output=None), None, "invalid_output"),
        (
            SimpleNamespace(
                stop_reason="end_turn",
                parsed_output=_AIOutput(recommendations=[_AIPick(book_id=42, reason="x")]),
            ),
            None,
            "no_valid_picks",
        ),
        (
            None,
            anthropic.APIConnectionError(request=httpx.Request("POST", "https://example.test")),
            "connection",
        ),
    ],
)
async def test_claude_failures_become_unavailable(
    response: Any, error: Exception | None, reason: str
) -> None:
    provider = claude_with(_FakeMessages(response, error))
    with pytest.raises(RecommenderUnavailable) as exc:
        await provider.recommend(PROFILE, Answers(), CANDIDATES, limit=5)
    assert exc.value.reason == reason


def test_ai_provider_needs_key(settings: Settings) -> None:
    assert recommender.ai_provider(settings) is None
    no_key = settings.model_copy(update={"ai_provider": "anthropic", "anthropic_api_key": None})
    assert recommender.ai_provider(no_key) is None


# ───────────────────────────── Servis ─────────────────────────────


async def test_ai_picks_are_saved_and_topped_up(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session, 7001)
    ai = FakeAI(count=1)
    result = await recommender.recommend(
        session, user, Answers(want=Want.KNOWLEDGE), settings=settings,
        today=local_today(TZ), provider=ai,
    )  # fmt: skip
    assert result.by_ai
    assert result.request.provider == "anthropic" and result.request.model == "fake-model"
    assert result.request.latency_ms is not None
    assert len(ai.calls[0]) <= AI_CANDIDATES
    # AI bitta tanladi — qoidaviy natijalar bilan kamida 3 taga to‘ldirildi.
    assert len(result.items) == 3
    assert result.items[0].reason == "AI sababi"
    assert len({item.book.id for item in result.items}) == 3


async def test_ai_failure_falls_back_to_rules(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session, 7002)
    result = await recommender.recommend(
        session, user, Answers(), settings=settings, today=local_today(TZ),
        provider=FakeAI(error="connection"),
    )  # fmt: skip
    assert not result.by_ai
    assert result.request.provider == "rules"
    assert result.request.fallback_reason == "connection"
    assert 3 <= len(result.items) <= recommender.LIMIT


async def test_daily_ai_limit(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session, 7003)
    limited = settings.model_copy(update={"ai_daily_limit": 1})
    ai = FakeAI()
    first = await recommender.recommend(
        session, user, Answers(), settings=limited, today=local_today(TZ), provider=ai
    )
    second = await recommender.recommend(
        session, user, Answers(), settings=limited, today=local_today(TZ), provider=ai
    )
    assert first.by_ai and not second.by_ai
    assert second.request.fallback_reason == "daily_limit"
    assert len(ai.calls) == 1  # limitdan keyin AI chaqirilmaydi


async def test_failed_ai_attempts_count_toward_limit(
    session: AsyncSession, settings: Settings
) -> None:
    user = await make_user(session, 7010)
    limited = settings.model_copy(update={"ai_daily_limit": 1})
    broken = FakeAI(error="timeout")
    await recommender.recommend(
        session, user, Answers(), settings=limited, today=local_today(TZ), provider=broken
    )
    again = await recommender.recommend(
        session, user, Answers(), settings=limited, today=local_today(TZ), provider=broken
    )
    assert again.request.fallback_reason == "daily_limit" and len(broken.calls) == 1


async def test_shelf_books_excluded_and_results_private(
    session: AsyncSession, settings: Settings
) -> None:
    user = await make_user(session, 7004)
    other = await make_user(session, 7005)
    history = await category_id(session, "tarix")
    sapiens = await book_id(session, "sapiens")
    await shelf.set_status(session, user_id=user.id, book_id=sapiens, status=ShelfStatus.WANT)

    result = await recommender.recommend(
        session, user, Answers(want=Want.KNOWLEDGE, category_id=history), settings=settings,
        today=local_today(TZ),
    )  # fmt: skip
    ids = {item.book.id for item in result.items}
    assert sapiens not in ids
    assert any("«Tarix» janrida" in item.reason for item in result.items)
    assert await recommender.load(session, result.request.id, other.id) is None
    loaded = await recommender.load(session, result.request.id, user.id)
    assert loaded is not None and [i.book.id for i in loaded.items] == [
        i.book.id for i in result.items
    ]


async def test_free_text_topic_is_used(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session, 7006)
    result = await recommender.recommend(
        session, user, Answers(topic_text="koinot"), settings=settings, today=local_today(TZ)
    )
    assert result.items[0].book.slug in {"kosmos", "vaqtning-qisqacha-tarixi"}
    assert "siz yozgan mavzuga mos" in result.items[0].reason.lower()


async def test_more_options_do_not_repeat(session: AsyncSession, settings: Settings) -> None:
    user = await make_user(session, 7007)
    answers = Answers(want=Want.FICTION)
    first = await recommender.recommend(
        session, user, answers, settings=settings, today=local_today(TZ)
    )
    seen = await recommender.recently_recommended(
        session, user.id, answers, utcnow() - recommender.REPEAT_WINDOW
    )
    assert set(seen) == {item.book.id for item in first.items}
    second = await recommender.recommend(
        session, user, answers, settings=settings, today=local_today(TZ), exclude=seen
    )
    assert second.items and not set(seen) & {item.book.id for item in second.items}
    # Boshqa javoblar bilan berilgan tavsiyalar bu ro‘yxatga kirmaydi.
    other = await recommender.recently_recommended(
        session, user.id, Answers(want=Want.GROWTH), utcnow() - recommender.REPEAT_WINDOW
    )
    assert other == []


async def test_daily_pick_is_stable_and_not_on_shelf(session: AsyncSession) -> None:
    user = await make_user(session, 7008)
    today = local_today(TZ)
    first = await recommender.daily_pick(session, user, today)
    again = await recommender.daily_pick(session, user, today)
    assert first is not None and again is not None and first.id == again.id
    await shelf.set_status(session, user_id=user.id, book_id=first.id, status=ShelfStatus.WANT)
    after = await recommender.daily_pick(session, user, today)
    assert after is not None and after.id != first.id


async def test_finishing_recommended_book_gives_bonus_once(
    session: AsyncSession, settings: Settings
) -> None:
    user = await make_user(session, 7009)
    today = local_today(TZ)
    result = await recommender.recommend(session, user, Answers(), settings=settings, today=today)
    recommended = result.items[0].book.slug
    outcome = await finish(session, user, recommended, verified=True, today=today)
    assert any(texts.REWARD_RECOMMENDED in notice for notice in outcome.notices)
    assert await coins_for(session, user, CoinReason.RECOMMENDED_BOOK) == 10

    # Tavsiya qilinmagan kitob — bonus yo‘q; tasdiqlanmagan tugatish ham bonus bermaydi.
    shown = {item.book.slug for item in result.items}
    other_slug = next(s for s in ("kosmos", "sapiens", "sarob", "oq-kema") if s not in shown)
    await finish(session, user, other_slug, verified=True, today=today)
    assert await coins_for(session, user, CoinReason.RECOMMENDED_BOOK) == 10
    second = result.items[1].book.slug
    await finish(session, user, second, verified=False, today=today)
    assert await coins_for(session, user, CoinReason.RECOMMENDED_BOOK) == 10


# ───────────────────────────── Bot ─────────────────────────────


def _label(h: BotHarness, prefix: str) -> str:
    return next(label for label in h.labels(UID) if label.startswith(prefix))


async def test_recommendation_flow_in_bot(harness: BotHarness) -> None:
    await onboard(harness)
    await harness.click(UID, texts.BTN_TO_MENU)
    await harness.click(UID, texts.MENU_RECOMMEND)
    assert "Kitob tavsiyasi" in harness.last_text(UID)
    assert texts.REC_PROVIDER_RULES in harness.last_text(UID)
    assert texts.BTN_REC_LAST not in harness.labels(UID)

    await harness.click(UID, texts.BTN_REC_START)
    assert "1/5" in harness.last_text(UID)
    await harness.click(UID, texts.REC_WANT_OPTIONS["k"])
    assert "2/5" in harness.last_text(UID)
    history = next(label for label in harness.labels(UID) if "Tarix" in label)
    assert history.startswith("⭐")  # onboarding’da tanlangan sevimli janr
    await harness.click(UID, history)
    assert "3/5" in harness.last_text(UID)

    await harness.click(UID, texts.BTN_REC_OWN_TOPIC)
    await harness.send_sticker(UID)
    assert harness.last_text(UID) == texts.REC_TOPIC_INVALID.format(min=2, max=60)
    await harness.send(UID, "x")
    assert harness.last_text(UID) == texts.REC_TOPIC_INVALID.format(min=2, max=60)
    await harness.send(UID, "tarix va jamiyat")
    assert "4/5" in harness.last_text(UID)
    await harness.click(UID, texts.BTN_BACK)  # orqaga — mavzu savoli
    assert "3/5" in harness.last_text(UID)
    await harness.click(UID, texts.BTN_REC_OWN_TOPIC)
    await harness.send(UID, "tarix va jamiyat")
    await harness.click(UID, texts.BTN_ANY)
    assert "5/5" in harness.last_text(UID)
    await harness.click(UID, texts.REC_MOOD_OPTIONS["d"])

    text = harness.last_text(UID)
    assert "Siz uchun tanlangan kitoblar" in text and texts.REC_NOTE_RULES in text
    assert "siz yozgan mavzuga mos" in text.lower()
    first_titles = [label for label in harness.labels(UID) if label[0].isdigit()]
    assert 3 <= len(first_titles) <= 5

    # Kitob kartochkasi → “Orqaga” tavsiyalarga qaytaradi.
    await harness.click(UID, first_titles[0])
    assert "Siz uchun tanlangan" not in harness.last_text(UID)
    await harness.click(UID, texts.BTN_BACK)
    assert "Siz uchun tanlangan kitoblar" in harness.last_text(UID)

    await harness.click(UID, texts.BTN_REC_MORE)
    more_titles = [label for label in harness.labels(UID) if label[0].isdigit()]
    strip = lambda labels: {label.split(". ", 1)[1] for label in labels}  # noqa: E731
    assert more_titles and not strip(first_titles) & strip(more_titles)

    await harness.click(UID, texts.BTN_BACK)
    assert texts.BTN_REC_LAST in harness.labels(UID)


async def test_bot_uses_ai_provider_and_daily_book(
    harness: BotHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeAI(count=3)
    monkeypatch.setitem(harness.dp.workflow_data, "ai_recommender", fake)
    await onboard(harness)
    await harness.click(UID, texts.BTN_TO_MENU)
    await harness.click(UID, texts.MENU_RECOMMEND)
    assert texts.REC_PROVIDER_AI in harness.last_text(UID)
    await harness.click(UID, texts.BTN_REC_START)
    for _ in range(5):
        await harness.click(UID, texts.BTN_ANY)
    text = harness.last_text(UID)
    assert texts.REC_NOTE_AI in text and "AI sababi" in text
    assert len(fake.calls) == 1

    await harness.click(UID, texts.BTN_BACK)
    await harness.click(UID, texts.BTN_REC_DAILY)
    assert texts.REC_DAILY_NOTICE.split(" — ")[0] in harness.last_text(UID)
    await harness.click(UID, texts.BTN_BACK)
    assert "Kitob tavsiyasi" in harness.last_text(UID)


async def test_menu_has_no_placeholder_sections(harness: BotHarness) -> None:
    await onboard(harness)
    await harness.click(UID, texts.BTN_TO_MENU)
    await harness.click(UID, texts.MENU_RECOMMEND)
    assert "tayyorlanmoqda" not in harness.last_text(UID)


# ───────────────────────────── API ─────────────────────────────


@pytest_asyncio.fixture(loop_scope="session")
async def ai_client(
    settings: Settings, sessionmaker: async_sessionmaker[AsyncSession]
) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(settings)
    app.state.settings = settings
    app.state.sessionmaker = sessionmaker
    app.state.ai_recommender = FakeAI(count=4)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_recommendations_api(client: httpx.AsyncClient) -> None:
    url = "/api/v1/recommendations"
    assert (await client.post(url, json={})).status_code == 401
    assert (await client.post(url, json={"want": "xyz"}, headers=auth())).status_code == 422
    assert (await client.post(url, json={"topic_text": "x"}, headers=auth())).status_code == 422

    created = await client.post(
        url, json={"want": "knowledge", "topic_text": "koinot"}, headers=auth()
    )
    assert created.status_code == 201
    body = created.json()
    assert body["source"] == "rules" and body["fallback_reason"] is None
    assert 3 <= len(body["items"]) <= 5
    assert [i["position"] for i in body["items"]] == list(range(1, len(body["items"]) + 1))
    assert all(i["reason"] and i["book"]["title"] for i in body["items"])

    own = await client.get(f"{url}/{body['id']}", headers=auth())
    assert own.status_code == 200 and own.json()["items"] == body["items"]
    assert (await client.get(f"{url}/{body['id']}", headers=auth(778))).status_code == 404

    more = await client.post(
        url, json={"want": "knowledge", "topic_text": "koinot", "exclude_recent": True},
        headers=auth(),
    )  # fmt: skip
    seen = {i["book"]["id"] for i in body["items"]}
    assert not seen & {i["book"]["id"] for i in more.json()["items"]}

    daily = await client.get(f"{url}/daily", headers=auth())
    assert daily.status_code == 200 and daily.json()["title"]


async def test_recommendations_api_with_ai(ai_client: httpx.AsyncClient) -> None:
    response = await ai_client.post("/api/v1/recommendations", json={}, headers=auth(779))
    assert response.status_code == 201
    body = response.json()
    assert body["source"] == "ai" and len(body["items"]) == 4
    assert body["items"][0]["reason"] == "AI sababi"


def test_rules_match_word_starts_only() -> None:
    # «ona» kalit so‘zi «zamonaviy» ichida bor, lekin bu kitob muhabbat/oila haqida emas.
    modern = candidate(1, "Zamonaviy", 1, search_text="zamonaviy texnologiyalar")
    mother = candidate(2, "Onam", 2, search_text="onasi haqida qissa")
    answers = Answers(topic=Topic.LOVE)
    best = {s.candidate.book_id: s for s in rank([modern, mother], PROFILE, answers)}
    assert not best[1].reasons
    assert reason_text(best[2]) == "«Muhabbat va oila» mavzusiga yaqin."


def test_rules_whole_word_keywords() -> None:
    guide = candidate(1, "Qo‘llanma", 1, search_text="odatlar boyicha qollanma")
    rich = candidate(2, "Boy ota", 2, search_text="boy ota kambagal ota")
    best = {
        s.candidate.book_id: s for s in rank([guide, rich], PROFILE, Answers(topic=Topic.MONEY))
    }
    assert not best[1].reasons and best[2].reasons
