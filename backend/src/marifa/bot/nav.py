"""“Orqaga” navigatsiyasi: kitob yoki muallif sahifasi qayerdan ochilgani callback ichida saqlanadi.

Format: `<tur>.<id>.<sahifa>` — masalan `cat.5.2` (5-janr, 3-sahifa), `search.81.0`.
Callback ma’lumoti 64 baytdan oshmasligi uchun qisqa va FSM’ga bog‘liq emas (bot qayta
ishga tushsa ham tugmalar ishlayveradi).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from aiogram.filters.callback_data import CallbackData

from marifa.bot.callbacks import AuthorCb, BookCb, LibCb, RecCb, SearchCb, StatsCb


class OriginKind(StrEnum):
    HOME = "home"
    CATEGORY = "cat"
    NEW = "new"
    POPULAR = "pop"
    TRENDING = "trend"
    MOST_READ = "read"
    TOP_RATED = "rated"
    AUTHORS = "authors"
    SEARCH = "search"
    AUTHOR = "author"
    BOOK = "book"
    SHELF = "shelf"  # id — javon bo‘limi indeksi
    STATS = "stats"
    REC = "rec"  # id — saqlangan tavsiya (0 — kun kitobi, tavsiya bo‘limi bosh sahifasi)


@dataclass(frozen=True, slots=True)
class Origin:
    kind: OriginKind = OriginKind.HOME
    id: int = 0
    page: int = 0

    def encode(self) -> str:
        return f"{self.kind.value}.{self.id}.{self.page}"

    @classmethod
    def decode(cls, raw: str) -> Origin:
        try:
            kind, ident, page = raw.split(".")
            return cls(OriginKind(kind), max(0, int(ident)), max(0, int(page)))
        except ValueError:
            return cls()

    def back_callback(self) -> CallbackData:
        """Shu manbaga qaytaruvchi tugma."""
        match self.kind:
            case OriginKind.CATEGORY:
                return LibCb(v="cat", id=self.id, p=self.page)
            case (
                OriginKind.NEW
                | OriginKind.POPULAR
                | OriginKind.TRENDING
                | OriginKind.MOST_READ
                | OriginKind.TOP_RATED
                | OriginKind.AUTHORS
            ):
                return LibCb(v=self.kind.value, p=self.page)
            case OriginKind.SEARCH:
                return SearchCb(id=self.id, p=self.page)
            case OriginKind.AUTHOR:
                return AuthorCb(id=self.id)
            case OriginKind.BOOK:
                return BookCb(id=self.id)
            case OriginKind.SHELF:
                return LibCb(v="sh", id=self.id, p=self.page)
            case OriginKind.STATS:
                return StatsCb()
            case OriginKind.REC:
                return RecCb(a="show", id=self.id) if self.id else RecCb(a="home")
            case _:
                return LibCb(v="home")
