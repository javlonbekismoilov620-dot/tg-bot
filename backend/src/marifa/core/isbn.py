"""ISBN-10 / ISBN-13 tekshiruvi (nazorat raqami bilan)."""

from __future__ import annotations


def normalize_isbn(raw: str) -> str | None:
    """Defis va bo‘shliqlarni olib tashlaydi; yaroqsiz bo‘lsa `None`."""
    value = raw.replace("-", "").replace(" ", "").upper()
    if len(value) == 10 and _valid_isbn10(value):
        return value
    if len(value) == 13 and _valid_isbn13(value):
        return value
    return None


def _valid_isbn10(value: str) -> bool:
    if not (value[:9].isdigit() and (value[9].isdigit() or value[9] == "X")):
        return False
    digits = [int(c) for c in value[:9]] + [10 if value[9] == "X" else int(value[9])]
    return sum((10 - i) * d for i, d in enumerate(digits)) % 11 == 0


def _valid_isbn13(value: str) -> bool:
    if not value.isdigit() or not value.startswith(("978", "979")):
        return False
    total = sum((3 if i % 2 else 1) * int(c) for i, c in enumerate(value))
    return total % 10 == 0
