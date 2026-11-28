"""Kutubxona va qidiruv ekranlari (sof funksiyalar)."""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton

from marifa.bot import texts
from marifa.bot.callbacks import AuthorCb, BookCb, LibCb, NavCb, RevCb, SearchCb, Section
from marifa.bot.keyboards.common import builder, button, nav_row
from marifa.bot.nav import Origin, OriginKind
from marifa.bot.views.format import e, format_number
from marifa.bot.views.screens import Screen
from marifa.db.models import Author, Book, BookSource, Category, ShelfEntry
from marifa.services.catalog import AuthorRow, LibraryOverview, Page
from marifa.services.shelf import BookReaderStats

BUTTON_MAX = 56


def _short(text: str, limit: int = BUTTON_MAX) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def authors_line(book: Book) -> str:
    return ", ".join(author.name for author in book.authors)


def book_button(book: Book, origin: Origin) -> InlineKeyboardButton:
    label = book.title
    if book.authors:
        label = f"{book.title} — {authors_line(book)}"
    return button(_short(label), BookCb(id=book.id, o=origin.encode()))


def _page_suffix(page: Page[object]) -> str:
    return texts.LIST_PAGE.format(page=page.page + 1, pages=page.pages) if page.pages > 1 else ""


def _pagination(
    page: Page[object], make: Callable[[int], CallbackData]
) -> list[InlineKeyboardButton]:
    row: list[InlineKeyboardButton] = []
    if page.has_prev:
        row.append(button(texts.BTN_PREV, make(page.page - 1)))
    if page.has_next:
        row.append(button(texts.BTN_NEXT_PAGE, make(page.page + 1)))
    return row


def format_year(year: int) -> str:
    return texts.YEAR_BC.format(year=-year) if year < 0 else texts.YEAR_AD.format(year=year)


# ───────────────────────────── Kutubxona bosh sahifasi ─────────────────────────────


def library_home(
    overview: LibraryOverview,
    categories: Sequence[Category],
    counts: dict[int, int],
    favorites: Collection[int],
) -> Screen:
    kb = builder()
    if overview.books == 0:
        kb.row(*nav_row())
        return Screen(texts.LIBRARY_EMPTY, kb.as_markup())

    kb.row(button(texts.BTN_MY_SHELF, LibCb(v="shelf")))
    kb.row(button(texts.BTN_NEW, LibCb(v="new")), button(texts.BTN_POPULAR, LibCb(v="pop")))
    kb.row(
        button(texts.BTN_TRENDING, LibCb(v="trend")), button(texts.BTN_MOST_READ, LibCb(v="read"))
    )
    kb.row(
        button(texts.BTN_TOP_RATED, LibCb(v="rated")), button(texts.BTN_AUTHORS, LibCb(v="authors"))
    )

    visible = [c for c in categories if counts.get(c.id)]
    # Foydalanuvchining sevimli janrlari birinchi o‘rinda.
    visible.sort(key=lambda c: (c.id not in favorites, c.sort_order))
    genre_buttons = [
        button(
            f"{texts.FAVORITE_MARK} {c.name}" if c.id in favorites else c.label,
            LibCb(v="cat", id=c.id),
        )
        for c in visible
    ]
    for index in range(0, len(genre_buttons), 2):
        kb.row(*genre_buttons[index : index + 2])

    kb.row(button(texts.BTN_SEARCH, NavCb(to=Section.SEARCH)), *nav_row())
    return Screen(
        texts.LIBRARY.format(
            books=format_number(overview.books), authors=format_number(overview.authors)
        ),
        kb.as_markup(),
    )


# ───────────────────────────── Ro‘yxatlar ─────────────────────────────


def book_list(
    *,
    title: str,
    page: Page[Book],
    origin_kind: OriginKind,
    origin_id: int,
    make_page: Callable[[int], CallbackData],
    back: CallbackData,
    note: str = "",
    empty_text: str,
) -> Screen:
    kb = builder()
    if page.total == 0:
        kb.row(*nav_row(back))
        return Screen(f"{title}\n\n{empty_text}", kb.as_markup())

    origin = Origin(origin_kind, origin_id, page.page)
    for book in page.items:
        kb.row(book_button(book, origin))
    if row := _pagination(page, make_page):
        kb.row(*row)
    kb.row(*nav_row(back))
    text = texts.LIST_HEADER.format(
        title=title, count=format_number(page.total), page=_page_suffix(page)
    )
    return Screen(f"{text}{note}{texts.LIST_HINT}", kb.as_markup())


def category_list(category: Category, page: Page[Book]) -> Screen:
    return book_list(
        title=f"{category.emoji} <b>{e(category.name)}</b>",
        page=page,
        origin_kind=OriginKind.CATEGORY,
        origin_id=category.id,
        make_page=lambda p: LibCb(v="cat", id=category.id, p=p),
        back=LibCb(v="home"),
        empty_text=texts.LIST_EMPTY_CATEGORY,
    )


_COLLECTION_ORIGINS = {
    "new": OriginKind.NEW,
    "pop": OriginKind.POPULAR,
    "trend": OriginKind.TRENDING,
    "read": OriginKind.MOST_READ,
    "rated": OriginKind.TOP_RATED,
}


def collection_list(view: str, page: Page[Book]) -> Screen:
    return book_list(
        title=texts.COLLECTION_TITLES[view],
        page=page,
        origin_kind=_COLLECTION_ORIGINS[view],
        origin_id=0,
        make_page=lambda p: LibCb(v=view, p=p),
        back=LibCb(v="home"),
        note=texts.COLLECTION_NOTES[view],
        empty_text=texts.COLLECTION_EMPTY[view],
    )


def authors_list(page: Page[AuthorRow]) -> Screen:
    kb = builder()
    origin = Origin(OriginKind.AUTHORS, 0, page.page)
    for row in page.items:
        kb.row(
            button(
                _short(f"{row.author.name} · {row.books}"),
                AuthorCb(id=row.author.id, o=origin.encode()),
            )
        )
    if nav := _pagination(page, lambda p: LibCb(v="authors", p=p)):
        kb.row(*nav)
    kb.row(*nav_row(LibCb(v="home")))
    return Screen(
        texts.AUTHORS_LIST.format(count=format_number(page.total), page=_page_suffix(page)),
        kb.as_markup(),
    )


# ───────────────────────────── Kitob va muallif sahifalari ─────────────────────────────


def book_card(
    book: Book,
    *,
    viewers: int,
    sources: Sequence[BookSource],
    origin: Origin,
    entry: ShelfEntry | None = None,
    readers: BookReaderStats | None = None,
    reviews_count: int = 0,
) -> Screen:
    from marifa.bot.views.reading import readers_line, shelf_block, shelf_buttons

    facts: list[str] = []
    if book.categories:
        facts.append(
            texts.BOOK_FACT_GENRES.format(value=", ".join(e(c.name) for c in book.categories))
        )
    if book.publication_year is not None:
        facts.append(texts.BOOK_FACT_YEAR.format(value=format_year(book.publication_year)))
    if book.language:
        language = texts.LANGUAGE_NAMES.get(book.language, book.language)
        facts.append(texts.BOOK_FACT_LANGUAGE.format(value=language))
    if book.page_count:
        facts.append(texts.BOOK_FACT_PAGES.format(value=format_number(book.page_count)))
    if book.publisher is not None:
        facts.append(texts.BOOK_FACT_PUBLISHER.format(value=e(book.publisher.name)))
    if book.isbn:
        facts.append(texts.BOOK_FACT_ISBN.format(value=book.isbn))

    original = ""
    if book.original_title and book.original_title != book.title:
        original = texts.BOOK_ORIGINAL.format(original=e(book.original_title))

    text = texts.BOOK_CARD.format(
        title=e(book.title),
        original=original,
        authors=e(authors_line(book)) or "—",
        description=(
            texts.BOOK_DESCRIPTION.format(text=e(book.description)) if book.description else ""
        ),
        facts="\n".join(facts),
        tags=(
            texts.BOOK_TAGS.format(value="  ·  ".join(e(t.name) for t in book.tags))
            if book.tags
            else ""
        ),
        viewers=(texts.BOOK_VIEWERS.format(count=format_number(viewers)) if viewers else "")
        + readers_line(readers)
        + shelf_block(entry, book),
        sources_note=texts.BOOK_HAS_SOURCES if sources else texts.BOOK_NO_SOURCES,
    )

    kb = builder()
    for row in shelf_buttons(book, entry, origin):
        kb.row(*row)
    kb.row(
        button(
            texts.BTN_REVIEWS.format(count=reviews_count),
            RevCb(a="list", b=book.id, o=origin.encode()),
        )
    )
    for source in sources:
        template = texts.SOURCE_BUTTONS.get(source.kind, "{label}")
        kb.row(
            InlineKeyboardButton(text=_short(template.format(label=source.label)), url=source.url)
        )
    here = Origin(OriginKind.BOOK, book.id)
    for author in book.authors:
        kb.row(
            button(
                _short(texts.AUTHOR_BUTTON.format(name=author.name)),
                AuthorCb(id=author.id, o=here.encode()),
            )
        )
    kb.row(*nav_row(origin.back_callback()))
    return Screen(text, kb.as_markup(), preview_url=book.cover_url)


def author_card(author: Author, books: Sequence[Book], origin: Origin) -> Screen:
    kb = builder()
    here = Origin(OriginKind.AUTHOR, author.id)
    for book in books:
        kb.row(button(_short(book.title), BookCb(id=book.id, o=here.encode())))
    # Manba noma’lum bo‘lsa — ierarxik “orqaga”: muallif sahifasining ota-sahifasi — mualliflar.
    back = LibCb(v="authors") if origin.kind is OriginKind.HOME else origin.back_callback()
    kb.row(*nav_row(back))
    text = texts.AUTHOR_CARD.format(
        name=e(author.name),
        years=texts.AUTHOR_YEARS.format(years=e(author.years)) if author.years else "",
        bio=texts.AUTHOR_BIO.format(bio=e(author.bio)) if author.bio else "",
        count=len(books),
    )
    return Screen(text, kb.as_markup(), preview_url=author.photo_url)


def not_found(text: str) -> Screen:
    kb = builder()
    kb.row(*nav_row(LibCb(v="home")))
    return Screen(text, kb.as_markup())


# ───────────────────────────── Qidiruv ─────────────────────────────


def search_prompt() -> Screen:
    kb = builder()
    kb.row(button(texts.BTN_LIBRARY, NavCb(to=Section.LIBRARY)), *nav_row())
    return Screen(texts.SEARCH_PROMPT, kb.as_markup())


def search_results(
    query: str, search_id: int, page: Page[Book], authors: Sequence[Author]
) -> Screen:
    kb = builder()
    if page.total == 0 and not authors:
        kb.row(button(texts.BTN_LIBRARY, NavCb(to=Section.LIBRARY)), *nav_row())
        return Screen(texts.SEARCH_EMPTY.format(query=e(query)), kb.as_markup())

    origin = Origin(OriginKind.SEARCH, search_id, page.page)
    if page.page == 0:
        for author in authors:
            kb.row(
                button(
                    _short(texts.AUTHOR_BUTTON.format(name=author.name)),
                    AuthorCb(id=author.id, o=origin.encode()),
                )
            )
    for book in page.items:
        kb.row(book_button(book, origin))
    if row := _pagination(page, lambda p: SearchCb(id=search_id, p=p)):
        kb.row(*row)
    kb.row(button(texts.BTN_NEW_SEARCH, NavCb(to=Section.SEARCH)), *nav_row())
    return Screen(
        texts.SEARCH_RESULTS.format(
            query=e(query), count=format_number(page.total), page=_page_suffix(page)
        ),
        kb.as_markup(),
    )
