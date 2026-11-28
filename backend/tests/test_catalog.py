"""Sprint 2: katalog servislari, qidiruv, import va navigatsiya (haqiqiy PostgreSQL)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot.callbacks import AuthorCb, BookCb, LibCb, SearchCb
from marifa.bot.nav import Origin, OriginKind
from marifa.core.isbn import normalize_isbn
from marifa.core.text_search import normalize
from marifa.db.models import Author, Book, BookSource, Category, User
from marifa.services import catalog
from marifa.services.catalog import BookSort
from marifa.services.catalog_import import (
    CatalogImportError,
    CatalogIn,
    import_catalog,
)
from marifa.services.users import TelegramProfile, sync_telegram_user

TODAY = date(2026, 11, 28)


async def make_user(session: AsyncSession, telegram_id: int) -> User:
    return (
        await sync_telegram_user(session, TelegramProfile(telegram_id=telegram_id, first_name="T"))
    ).user


async def book_id(session: AsyncSession, slug: str) -> int:
    return (await session.execute(select(Book.id).where(Book.slug == slug))).scalar_one()


# ───────────────────────────── Normallashtirish ─────────────────────────────


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Ўткан кунлар", "otkan kunlar"),
        ("O‘tkan kunlar", "otkan kunlar"),
        ("O'tkan  KUNLAR!", "otkan kunlar"),
        ("Gʻafur Gʻulom", "gafur gulom"),
        ("Достоевский", "dostoyevskiy"),
        ("Ёшлик", "yoshlik"),
        ("Подъезд", "podyezd"),
        ("Ҳошимов", "hoshimov"),
        ("Şehir", "shehir"),
        ("Café 1984", "cafe 1984"),
        ("%_", ""),
    ],
)
def test_normalize(raw: str, expected: str) -> None:
    assert normalize(raw) == expected


def test_isbn_checksum() -> None:
    assert normalize_isbn("978-0-306-40615-7") == "9780306406157"
    assert normalize_isbn("0-306-40615-2") == "0306406152"
    assert normalize_isbn("978-0-306-40615-8") is None
    assert normalize_isbn("123") is None


# ───────────────────────────── Qidiruv ─────────────────────────────


@pytest.mark.parametrize(
    ("query", "expected_title"),
    [
        ("Ўткан кунлар", "O‘tkan kunlar"),  # kirill
        ("otkan kunlar", "O‘tkan kunlar"),  # apostrofsiz
        ("Достоевский", "Jinoyat va jazo"),  # muallif, kirill
        ("dostoevskiy", "Jinoyat va jazo"),  # xato yozilgan
        ("мастер и маргарита", "Master va Margarita"),  # asl nomi
        ("harry potter", "Garri Potter va falsafa toshi"),
        ("atomic habits", "Atom odatlar"),
        ("1984", "1984"),
        ("shum bola", "Shum bola"),
    ],
)
async def test_search_finds_books(session: AsyncSession, query: str, expected_title: str) -> None:
    page = await catalog.search_books(session, query)
    assert page.items, query
    assert page.items[0].title == expected_title


async def test_search_typo_tolerance_and_authors(session: AsyncSession) -> None:
    page = await catalog.search_books(session, "xoshimov")
    assert {b.title for b in page.items} == {"Dunyoning ishlari", "Ikki eshik orasi"}
    authors = await catalog.search_authors(session, "qodiry")
    assert authors[0].name == "Abdulla Qodiriy"


async def test_short_tokens_match_word_starts_only(session: AsyncSession) -> None:
    # «ok» so‘z o‘rtasidan («xoking») topilmasligi kerak
    page = await catalog.search_books(session, "ok")
    assert all(" ok" in f" {b.search_text}" for b in page.items)
    assert "Vaqtning qisqacha tarixi" not in {b.title for b in page.items}


@pytest.mark.parametrize("query", ["", "a", "%", "_ _", "asdfghjk"])
async def test_search_without_results(session: AsyncSession, query: str) -> None:
    assert (await catalog.search_books(session, query)).total == 0


async def test_search_log_is_private(session: AsyncSession) -> None:
    alice, bob = await make_user(session, 1), await make_user(session, 2)
    entry = await catalog.log_search(session, user_id=alice.id, query="Qodiriy", results=3)
    assert entry.normalized == "qodiriy"
    assert await catalog.get_search(session, entry.id, alice.id) is not None
    assert await catalog.get_search(session, entry.id, bob.id) is None


async def test_zero_result_queries_are_aggregated(session: AsyncSession) -> None:
    user = await make_user(session, 3)
    for query in ("Shaytanat", "shaytanat", "Ufq"):
        await catalog.log_search(session, user_id=user.id, query=query, results=0)
    await catalog.log_search(session, user_id=user.id, query="Sarob", results=1)
    top = await catalog.top_zero_result_queries(session, since=catalog_epoch())
    assert [(q.normalized, q.times) for q in top] == [("shaytanat", 2), ("ufq", 1)]


def catalog_epoch():  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime

    return datetime(2000, 1, 1, tzinfo=UTC)


# ───────────────────────────── Ro‘yxatlar va mashhurlik ─────────────────────────────


async def test_overview_and_category_counts(session: AsyncSession) -> None:
    overview = await catalog.overview(session)
    assert (overview.books, overview.authors) == (49, 42)
    counts = await catalog.category_book_counts(session)
    children = (
        await session.execute(select(Category.id).where(Category.slug == "bolalar-adabiyoti"))
    ).scalar_one()
    assert counts[children] == 6


async def test_pagination(session: AsyncSession) -> None:
    first = await catalog.list_books(session, sort=BookSort.NEW, today=TODAY, page_size=20)
    assert (first.total, first.pages, first.has_prev, first.has_next) == (49, 3, False, True)
    last = await catalog.list_books(session, sort=BookSort.NEW, today=TODAY, page=2, page_size=20)
    assert len(last.items) == 9 and not last.has_next
    ids = {b.id for b in first.items} | {b.id for b in last.items}
    assert len(ids) == 29  # sahifalar kesishmaydi


async def test_popular_and_trending_use_real_views(session: AsyncSession) -> None:
    # Ko‘rishlar yo‘q — ro‘yxatlar bo‘sh (sun’iy “mashhurlik” yo‘q)
    assert (await catalog.list_books(session, sort=BookSort.POPULAR, today=TODAY)).total == 0

    users = [await make_user(session, 100 + i) for i in range(3)]
    sarob, xamsa = await book_id(session, "sarob"), await book_id(session, "xamsa")
    for user in users:
        await catalog.record_view(session, user_id=user.id, book_id=sarob, today=TODAY)
        # Bir kunda takroriy ko‘rish hisoblanmaydi
        await catalog.record_view(session, user_id=user.id, book_id=sarob, today=TODAY)
    # Xamsa: 1 ta eski (8 kun oldin) ko‘rish — mashhur, lekin trendda emas
    await catalog.record_view(
        session, user_id=users[0].id, book_id=xamsa, today=TODAY - timedelta(days=8)
    )

    popular = await catalog.list_books(session, sort=BookSort.POPULAR, today=TODAY)
    assert [b.slug for b in popular.items] == ["sarob", "xamsa"]
    trending = await catalog.list_books(session, sort=BookSort.TRENDING, today=TODAY)
    assert [b.slug for b in trending.items] == ["sarob"]
    assert await catalog.book_viewers(session, sarob) == 3


async def test_authors_list_and_books(session: AsyncSession) -> None:
    page = await catalog.list_authors(session, page_size=50)
    assert page.total == 42
    names = [row.author.name for row in page.items]
    assert names == sorted(names)
    qodiriy = next(row for row in page.items if row.author.slug == "abdulla-qodiriy")
    assert qodiriy.books == 2
    books = await catalog.author_books(session, qodiriy.author.id)
    assert [b.title for b in books] == ["O‘tkan kunlar", "Mehrobdan chayon"]  # yil bo‘yicha


async def test_get_book_loads_everything(session: AsyncSession) -> None:
    book = await catalog.get_book(session, await book_id(session, "otkan-kunlar"))
    assert book is not None
    assert [a.name for a in book.authors] == ["Abdulla Qodiriy"]
    assert {c.slug for c in book.categories} == {"ozbek-adabiyoti", "badiiy-adabiyot"}
    assert {t.name for t in book.tags} == {"tarixiy roman", "muhabbat", "klassika"}
    assert book.publication_year == 1926 and book.language == "uz"
    assert await catalog.get_book(session, 999_999) is None


# ───────────────────────────── Import va huquqiy manbalar ─────────────────────────────


def _catalog(**book_overrides) -> CatalogIn:  # type: ignore[no-untyped-def]
    book = {
        "slug": "test-kitob",
        "title": "Test kitob",
        "authors": ["test-muallif"],
        "categories": ["badiiy-adabiyot"],
        "tags": ["Sinov"],
        "isbn": "978-0-306-40615-7",
        "cover_url": "https://example.org/cover.jpg",
        "sources": [
            {"kind": "buy", "label": "Do‘kon", "url": "https://example.org/buy"},
            {
                "kind": "public_domain_file",
                "label": "Wikisource",
                "url": "https://example.org/book.pdf",
                "license_note": "Jamoat mulki",
            },
        ],
    } | book_overrides
    return CatalogIn.model_validate(
        {"authors": [{"slug": "test-muallif", "name": "Test Muallif"}], "books": [book]}
    )


async def test_import_is_insert_only_by_default(session: AsyncSession) -> None:
    report = await import_catalog(session, _catalog())
    assert (report.books_created, report.authors_created) == (1, 1)
    again = await import_catalog(session, _catalog(title="Boshqa nom"))
    assert (again.books_created, again.books_skipped) == (0, 1)
    book = await catalog.get_book(session, await book_id(session, "test-kitob"))
    assert book is not None and book.title == "Test kitob"
    assert book.isbn == "9780306406157"
    assert [s.kind for s in book.sources] == ["buy", "public_domain_file"]
    assert book.search_text == "test kitob test muallif sinov badiiy adabiyot"


async def test_import_update_mode_rebuilds_relations(session: AsyncSession) -> None:
    await import_catalog(session, _catalog())
    report = await import_catalog(
        session, _catalog(title="Yangi nom", tags=[], sources=[]), update=True
    )
    assert report.books_updated == 1
    book = await catalog.get_book(session, await book_id(session, "test-kitob"))
    assert book is not None
    assert book.title == "Yangi nom" and book.tags == [] and book.sources == []
    assert book.search_text.startswith("yangi nom")


async def test_import_rejects_unknown_references(session: AsyncSession) -> None:
    with pytest.raises(CatalogImportError, match="noma’lum"):
        await import_catalog(session, _catalog(authors=["yoq-muallif"]))


@pytest.mark.parametrize(
    "override",
    [
        {"isbn": "978-0-306-40615-8"},  # nazorat raqami noto‘g‘ri
        {"cover_url": "http://example.org/c.jpg"},  # faqat https
        {"language": "xx"},
        {"categories": []},
        {
            "sources": [
                {"kind": "licensed_file", "label": "PDF", "url": "https://example.org/a.pdf"}
            ]
        },  # litsenziyasiz fayl
    ],
)
def test_import_validation(override: dict) -> None:  # type: ignore[type-arg]
    with pytest.raises(ValidationError):
        _catalog(**override)


async def test_database_enforces_license_for_files(session: AsyncSession) -> None:
    session.add(
        BookSource(
            book_id=await book_id(session, "sarob"),
            kind="licensed_file",
            label="PDF",
            url="https://example.org/a.pdf",
        )
    )
    with pytest.raises(IntegrityError):
        await session.flush()


async def test_database_rejects_insecure_cover(session: AsyncSession) -> None:
    book = await session.get_one(Book, await book_id(session, "sarob"))
    book.cover_url = "http://example.org/cover.jpg"
    with pytest.raises(IntegrityError):
        await session.flush()


async def test_seed_has_no_fabricated_edition_data(session: AsyncSession) -> None:
    """Nashrga bog‘liq maydonlar (ISBN, sahifalar, nashriyot) seed’da to‘ldirilmagan."""
    filled = await session.scalar(
        select(func.count(Book.id)).where(
            (Book.isbn.is_not(None))
            | (Book.page_count.is_not(None))
            | (Book.publisher_id.is_not(None))
        )
    )
    assert filled == 0
    assert await session.scalar(select(func.count(BookSource.id))) == 0
    assert await session.scalar(select(func.count(Author.id))) == 42


# ───────────────────────────── Navigatsiya ─────────────────────────────


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        (Origin(OriginKind.CATEGORY, 5, 2), LibCb(v="cat", id=5, p=2)),
        (Origin(OriginKind.POPULAR, 0, 1), LibCb(v="pop", p=1)),
        (Origin(OriginKind.AUTHORS, 0, 3), LibCb(v="authors", p=3)),
        (Origin(OriginKind.SEARCH, 81, 1), SearchCb(id=81, p=1)),
        (Origin(OriginKind.AUTHOR, 7), AuthorCb(id=7)),
        (Origin(OriginKind.BOOK, 12), BookCb(id=12)),
        (Origin(), LibCb(v="home")),
    ],
)
def test_origin_round_trip(origin: Origin, expected: object) -> None:
    assert Origin.decode(origin.encode()) == origin
    assert origin.back_callback() == expected


@pytest.mark.parametrize("raw", ["", "x", "cat.a.1", "unknown.1.1", "cat.1"])
def test_origin_decode_is_forgiving(raw: str) -> None:
    assert Origin.decode(raw) == Origin()


def test_callback_payloads_fit_limit() -> None:
    origin = Origin(OriginKind.SEARCH, 9_999_999_999, 9_999).encode()
    for cb in (
        BookCb(id=2**31, o=origin),
        AuthorCb(id=2**31, o=origin),
        SearchCb(id=2**62, p=9999),
    ):
        assert len(cb.pack().encode()) <= 64


async def test_out_of_range_page_falls_back_to_last(session: AsyncSession) -> None:
    page = await catalog.search_books(session, "roman", page=99)
    assert page.page == page.pages - 1 and page.items
