"""Boshlang‘ich kategoriyalar (janrlar) ro‘yxati.

Bu ma’lumotlar migratsiya orqali bazaga yoziladi; keyinchalik admin paneldan
boshqariladi. Slug — barqaror identifikator, nom va emoji o‘zgarishi mumkin.
"""

from __future__ import annotations

from typing import NamedTuple


class CategorySeed(NamedTuple):
    slug: str
    emoji: str
    name: str
    sort_order: int


DEFAULT_CATEGORIES: tuple[CategorySeed, ...] = (
    CategorySeed("badiiy-adabiyot", "📖", "Badiiy adabiyot", 10),
    CategorySeed("ozbek-adabiyoti", "🇺🇿", "O‘zbek adabiyoti", 20),
    CategorySeed("jahon-adabiyoti", "🌍", "Jahon adabiyoti", 30),
    CategorySeed("psixologiya", "🧠", "Psixologiya", 40),
    CategorySeed("shaxsiy-rivojlanish", "🌱", "Shaxsiy rivojlanish", 50),
    CategorySeed("biznes", "💼", "Biznes", 60),
    CategorySeed("falsafa", "🏛", "Falsafa", 70),
    CategorySeed("tarix", "📜", "Tarix", 80),
    CategorySeed("ilm-fan", "🔬", "Ilm-fan", 90),
    CategorySeed("diniy-marifiy", "🕌", "Diniy-ma’rifiy adabiyot", 100),
    CategorySeed("bolalar-adabiyoti", "🧸", "Bolalar adabiyoti", 110),
)

#: Onboarding va sozlamalarda tanlanadigan sevimli janrlar chegarasi.
MIN_FAVORITE_CATEGORIES = 1
MAX_FAVORITE_CATEGORIES = 5
