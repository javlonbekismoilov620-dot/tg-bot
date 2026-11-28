"""Tanga do‘koni: faqat kosmetik va qonuniy raqamli buyumlar (profil bezaklari)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ItemKind(StrEnum):
    FRAME = "frame"  # ism atrofidagi bezak
    BADGE = "badge"  # ism yonidagi nishon


@dataclass(frozen=True, slots=True)
class ShopItem:
    code: str
    kind: ItemKind
    emoji: str
    title: str
    price: int
    #: Ism atrofidagi bezak (ramka uchun): chap va o‘ng belgilar.
    decoration: tuple[str, str] = ("", "")


SHOP_ITEMS: tuple[ShopItem, ...] = (
    ShopItem("frame_leaf", ItemKind.FRAME, "🌿", "Yashil ramka", 100, ("🌿", "🌿")),
    ShopItem("frame_wave", ItemKind.FRAME, "🌊", "Moviy ramka", 150, ("🌊", "🌊")),
    ShopItem("frame_gold", ItemKind.FRAME, "✨", "Oltin ramka", 300, ("✨", "✨")),
    ShopItem("badge_moon", ItemKind.BADGE, "🌙", "Tungi kitobxon", 150),
    ShopItem("badge_owl", ItemKind.BADGE, "🦉", "Donishmand", 250),
    ShopItem("badge_crown", ItemKind.BADGE, "👑", "Premium kitobxon", 500),
)

ITEMS_BY_CODE: dict[str, ShopItem] = {item.code: item for item in SHOP_ITEMS}


def decorated_name(name: str, frame: str | None, badge: str | None) -> str:
    """Profil ko‘rinishi: ramka bezagi va nishon bilan ism (matn HTML-escape qilinmagan)."""
    result = name
    if frame and (item := ITEMS_BY_CODE.get(frame)) and item.kind is ItemKind.FRAME:
        left, right = item.decoration
        result = f"{left} {result} {right}"
    if badge and (item := ITEMS_BY_CODE.get(badge)) and item.kind is ItemKind.BADGE:
        result = f"{result} {item.emoji}"
    return result
