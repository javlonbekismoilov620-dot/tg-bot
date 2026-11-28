"""Qidiruv uchun matnni normallashtirish: lotin va kirill yozuvlari bitta ko‘rinishga keltiriladi.

Maqsad — foydalanuvchi qanday yozmasin, kitob topilsin:
    «Ўткан кунлар», «O‘tkan kunlar», «O'tkan kunlar», «otkan kunlar» → `otkan kunlar`
    «Достоевский» → `dostoyevskiy` (o‘zbek lotin imlosidagi «Dostoyevskiy» bilan bir xil)

Normallashtirilgan ko‘rinish faqat qidiruv uchun (DB’dagi `books.search_text`), foydalanuvchiga
ko‘rsatilmaydi.
"""

from __future__ import annotations

import re
import unicodedata

_YE_AFTER = set("аеёиоуыэюяўъьaeiou")

# O‘zbek kirill yozuvi (+ rus harflari) → lotin. Apostroflar keyin olib tashlanadi.
_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ё": "yo", "ж": "j", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p",
    "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "s", "ч": "ch",
    "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}  # fmt: skip

# Turkcha/boshqa lotin variantlari (ba’zi foydalanuvchilar shunday yozadi).
_LATIN_VARIANTS = {
    "ş": "sh", "ç": "ch", "ğ": "g", "ö": "o", "ü": "u", "ı": "i", "ñ": "n",
}  # fmt: skip

_APOSTROPHES = re.compile(r"['`´‘’ʻʼʹ′]")
_NON_WORD = re.compile(r"[^0-9a-z]+")


def _transliterate_cyrillic(text: str) -> str:
    out: list[str] = []
    previous = " "
    for char in text:
        if char == "е":
            # So‘z boshida, unli yoki ъ/ь dan keyin «ye», aks holda «e».
            out.append("ye" if previous in _YE_AFTER or not previous.isalpha() else "e")
        else:
            out.append(_CYRILLIC.get(char, char))
        previous = char
    return "".join(out)


def normalize(text: str) -> str:
    """Qidiruv kaliti: kichik harf, faqat lotin harflari va raqamlar, bitta bo‘shliq bilan."""
    value = text.lower()
    value = _transliterate_cyrillic(value)
    value = "".join(_LATIN_VARIANTS.get(char, char) for char in value)
    value = _APOSTROPHES.sub("", value)
    # Qolgan diakritik belgilarni olib tashlaymiz (é → e).
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = _NON_WORD.sub(" ", value)
    return " ".join(value.split())


def slugify(text: str) -> str:
    return normalize(text).replace(" ", "-")


_OG_RE = re.compile(r"([OoGg])['`ʻʼ’]")


def uz_typography(text: str) -> str:
    """O‘zbek lotin tipografiyasi: o'/g' → o‘/g‘, qolgan apostroflar → tutuq belgisi ’."""
    value = _OG_RE.sub(lambda m: m.group(1) + "‘", text)
    return re.sub(r"(?<=\w)['`ʼ](?=\w)", "’", value)
