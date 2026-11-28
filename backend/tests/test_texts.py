"""O‘zbekcha matnlar sifati: tipografiya, HTML va callback cheklovlari."""

from __future__ import annotations

import re
from collections.abc import Iterator

from marifa.bot import texts
from marifa.bot.callbacks import Act, NavCb, OnbCb, Section, SetCb
from marifa.core.enums import CoinReason, ReadingInterest


def _all_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _all_strings(key)
            yield from _all_strings(item)
    elif isinstance(value, tuple | list):
        for item in value:
            yield from _all_strings(item)


def _module_strings() -> list[str]:
    return [s for name, value in vars(texts).items() if name.isupper() for s in _all_strings(value)]


def test_no_ascii_apostrophes_in_uzbek_text() -> None:
    """o‘/g‘ uchun ‘ (U+2018), tutuq belgisi uchun ’ (U+2019) ishlatiladi."""
    offenders = [s for s in _module_strings() if re.search(r"[A-Za-z]['`ʻʼ][A-Za-z]", s)]
    assert offenders == []


def test_common_uzbek_words_are_spelled_correctly() -> None:
    joined = "\n".join(_module_strings()).lower()
    for wrong in ("o`", "g`", "ozbek", "korinadi", "ro'yxat", "malumot", "togri"):
        assert wrong not in joined, wrong


def test_html_tags_are_balanced() -> None:
    for s in _module_strings():
        for tag in ("b", "i", "code", "blockquote"):
            opening = len(re.findall(rf"<{tag}(?:\s[^>]*)?>", s))
            assert opening == s.count(f"</{tag}>"), s


def test_every_interest_and_reason_has_a_label() -> None:
    assert set(texts.INTEREST_LABELS) == set(ReadingInterest)
    assert set(texts.COIN_REASONS) == set(CoinReason)


def test_callback_payloads_fit_telegram_limit() -> None:
    payloads = [NavCb(to=section).pack() for section in Section]
    payloads += [OnbCb(act=act.value, val="goal_period").pack() for act in Act]
    payloads += [SetCb(act=act.value, val="9999").pack() for act in Act]
    assert max(len(p.encode()) for p in payloads) <= 64


def test_brand_name_is_configurable(settings) -> None:  # type: ignore[no-untyped-def]
    assert texts.fmt(texts.BOT_SHORT_DESCRIPTION).startswith(settings.app_name)
