"""Sprint 2 e2e: kutubxona, kitob va muallif sahifalari, qidiruv — foydalanuvchi kabi."""

from __future__ import annotations

from aiogram.types import LinkPreviewOptions

from marifa.bot import texts, ui
from marifa.bot.callbacks import SearchCb
from marifa.bot.nav import Origin, OriginKind
from marifa.bot.views import library as views
from marifa.bot.views.screens import Screen
from marifa.db.models import Author, Book, BookSource, Category
from tests.telegram_harness import BotHarness
from tests.test_bot_flows import UID, onboard

OTHER = 555_002


async def open_library(h: BotHarness, uid: int = UID) -> None:
    await onboard(h, uid)
    await h.click(uid, texts.BTN_TO_MENU)
    await h.click(uid, texts.MENU_LIBRARY)


async def test_library_home(harness: BotHarness) -> None:
    h = harness
    await open_library(h)
    text = h.last_text(UID)
    assert "49 ta kitob  ·  42 ta muallif" in text
    labels = h.labels(UID)
    # onboarding’da tanlangan janrlar (Badiiy adabiyot, Tarix) birinchi o‘rinda va ⭐ bilan
    genres = labels[labels.index(texts.BTN_AUTHORS) + 1 :]
    assert genres[:3] == ["⭐ Badiiy adabiyot", "⭐ Tarix", "🇺🇿 O‘zbek adabiyoti"]
    assert labels[0] == texts.BTN_MY_SHELF
    assert texts.BTN_SEARCH in labels and texts.BTN_HOME in labels


async def test_category_pagination_book_card_and_back(harness: BotHarness) -> None:
    h = harness
    await open_library(h)
    await h.click(UID, "⭐ Badiiy adabiyot")
    assert "24 ta kitob  ·  1/3-sahifa" in h.last_text(UID)
    assert texts.BTN_PREV not in h.labels(UID)
    await h.click(UID, texts.BTN_NEXT_PAGE)
    assert "2/3-sahifa" in h.last_text(UID)
    second_page = h.labels(UID)

    book_label = next(label for label in second_page if " — " in label)
    await h.click(UID, book_label)
    card = h.last_text(UID)
    assert "📖 <b>" in card
    assert "✅ Vazifa bajarildi: Yangi kitob bilan tanishish" in card
    assert "<blockquote expandable>" in card
    assert "🏷 Janr:" in card and "🌐 Asl tili:" in card
    assert texts.BOOK_NO_SOURCES.strip() in card
    assert "👁 1 kitobxon qiziqdi" in card

    await h.click(UID, texts.BTN_BACK)
    assert "2/3-sahifa" in h.last_text(UID)
    assert h.labels(UID) == second_page


async def test_book_author_navigation(harness: BotHarness) -> None:
    h = harness
    await open_library(h)
    await h.send(UID, "O‘tkan kunlar")
    await h.click(UID, "O‘tkan kunlar — Abdulla Qodiriy")
    card = h.last_text(UID)
    assert "📖 <b>O‘tkan kunlar</b>" in card
    assert "✍️ Abdulla Qodiriy" in card
    assert "📅 Nashr yili: 1926-yil" in card
    assert "🌐 Asl tili: o‘zbek tili" in card
    assert "🔖 tarixiy roman" in card or "tarixiy roman" in card

    await h.click(UID, "✍️ Abdulla Qodiriy")
    author = h.last_text(UID)
    assert "✍️ <b>Abdulla Qodiriy</b>" in author and "<i>1894–1938</i>" in author
    assert "Katalogdagi asarlari: <b>2</b> ta" in author
    await h.click(UID, "Mehrobdan chayon")
    assert "📖 <b>Mehrobdan chayon</b>" in h.last_text(UID)
    await h.click(UID, texts.BTN_BACK)  # → muallif sahifasi
    assert "✍️ <b>Abdulla Qodiriy</b>" in h.last_text(UID)
    # Ikkinchi darajada callback’da tarix saqlanmaydi — ierarxik ota-sahifa: mualliflar ro‘yxati
    await h.click(UID, texts.BTN_BACK)
    assert "✍️ <b>Mualliflar</b>" in h.last_text(UID)


async def test_collections_reflect_real_views(harness: BotHarness) -> None:
    h = harness
    await open_library(h)
    await h.click(UID, texts.BTN_POPULAR)
    assert texts.COLLECTION_EMPTY["pop"] in h.last_text(UID)
    await h.click(UID, texts.BTN_BACK)
    await h.click(UID, texts.BTN_NEW)
    assert "49 ta kitob" in h.last_text(UID)

    await h.send(UID, "Sarob")
    await h.click(UID, "Sarob — Abdulla Qahhor")
    await h.click(UID, texts.BTN_HOME)
    await h.click(UID, texts.MENU_LIBRARY)
    await h.click(UID, texts.BTN_TRENDING)
    assert "1 ta kitob" in h.last_text(UID)
    assert "Sarob — Abdulla Qahhor" in h.labels(UID)


async def test_authors_list(harness: BotHarness) -> None:
    h = harness
    await open_library(h)
    await h.click(UID, texts.BTN_AUTHORS)
    assert "42 ta muallif  ·  1/6-sahifa" in h.last_text(UID)
    first = h.labels(UID)[0]
    await h.click(UID, first)
    assert "Katalogdagi asarlari" in h.last_text(UID)
    await h.click(UID, texts.BTN_BACK)
    assert "42 ta muallif" in h.last_text(UID)


async def test_free_text_search_and_back_to_results(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "Ўткан кунлар")
    results = h.last(UID)
    assert "🔍 «Ўткан кунлар»" in results.text and "1 ta kitob topildi" in results.text
    await h.click(UID, "O‘tkan kunlar — Abdulla Qodiriy")
    await h.click(UID, texts.BTN_BACK)
    assert h.last_text(UID) == results.text

    await h.send(UID, "qodiry")
    assert "✍️ Abdulla Qodiriy" in h.labels(UID)  # muallif ham taklif qilinadi

    await h.send(UID, "x")
    assert h.last_text(UID) == texts.SEARCH_TOO_SHORT
    await h.send(UID, "shaytanat")
    assert "hech narsa topilmadi" in h.last_text(UID)


async def test_search_prompt_from_menu(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.click(UID, texts.BTN_TO_MENU)
    await h.click(UID, texts.MENU_SEARCH)
    assert "Kitob izlash" in h.last_text(UID)
    await h.send(UID, "tarixiy roman")
    assert "8 ta kitob topildi" in h.last_text(UID)


async def test_search_results_are_private(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "Hoshimov")
    await onboard(h, OTHER)
    # Boshqa foydalanuvchining qidiruvini ID bo‘yicha ochishga urinish
    await h.press(OTHER, SearchCb(id=1, p=0).pack())
    assert texts.SEARCH_EXPIRED in h.last_text(OTHER)


async def test_admin_sees_search_gaps(harness: BotHarness) -> None:
    h = harness
    admin = 900_001
    await onboard(h, admin)
    await h.send(admin, "Shaytanat")
    await h.send(admin, "shaytanat")
    await h.send(admin, "/admin")
    panel = h.last_text(admin)
    assert "📚 Kitoblar: <b>49</b>" in panel
    assert "Qidiruvlar (7 kun): <b>2</b>, natijasiz: <b>2</b>" in panel
    assert "• shaytanat — 2 marta" in panel


# ───────────────────────────── Manbalar va muqova (ekran darajasida) ─────────────────────────────


def _book_with_sources() -> Book:
    author = Author(id=1, slug="a", name="Abdulla Qodiriy")
    book = Book(
        id=10,
        slug="b",
        title="O‘tkan kunlar",
        original_title="O‘tkan kunlar",
        cover_url="https://cdn.example.org/otkan-kunlar.jpg",
        publication_year=-375,
    )
    book.authors = [author]
    book.categories = [Category(id=1, slug="c", name="Badiiy adabiyot", emoji="📖")]
    book.tags = []
    book.publisher = None
    book.sources = [
        BookSource(
            kind="read_online", label="Nashriyot", url="https://example.org/read", is_active=True
        ),
        BookSource(kind="buy", label="Do‘kon", url="https://example.org/buy", is_active=True),
    ]
    return book


def test_book_card_sources_cover_and_bc_year() -> None:
    book = _book_with_sources()
    screen = views.book_card(
        book, viewers=0, sources=book.sources, origin=Origin(OriginKind.CATEGORY, 1, 0)
    )
    buttons = [b for row in screen.markup.inline_keyboard for b in row]  # type: ignore[union-attr]
    urls = {b.text: b.url for b in buttons if b.url}
    assert urls == {
        "📖 O‘qish — Nashriyot": "https://example.org/read",
        "🛒 Sotib olish — Do‘kon": "https://example.org/buy",
    }
    assert texts.BOOK_HAS_SOURCES.strip() in screen.text
    assert "mil. avv. 375-yil" in screen.text
    assert "<i>O‘tkan kunlar</i>" not in screen.text  # asl nomi bir xil bo‘lsa takrorlanmaydi
    assert "👁" not in screen.text
    assert screen.link_preview == LinkPreviewOptions(
        url=book.cover_url, prefer_large_media=True, show_above_text=True
    )


async def test_cover_preview_is_sent_to_telegram(harness: BotHarness) -> None:
    sent = await ui.send(
        harness.bot, UID, Screen("x", None, preview_url="https://cdn.example.org/c.jpg")
    )
    assert sent.text == "x"
    request = harness.fake.requests[-1]
    assert request.link_preview_options == LinkPreviewOptions(  # type: ignore[union-attr]
        url="https://cdn.example.org/c.jpg", prefer_large_media=True, show_above_text=True
    )
