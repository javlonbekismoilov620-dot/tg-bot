"""Kitob tangalari iqtisodiyoti qoidalari.

Tamoyillar:
* Tanga faqat foydali faoliyat uchun beriladi va har bir tranzaksiya ledger’da saqlanadi.
* Har bir mukofotning `idempotency_key`i bor — bir xil mukofot ikki marta berilmaydi.
* Balans hech qachon manfiy bo‘lmaydi (DB darajasida CHECK constraint).
* Tangalar real pul emas va naqd pulga almashtirilmaydi.
"""

from __future__ import annotations

from dataclasses import dataclass

from marifa.core.enums import CoinReason

SIGNUP_BONUS = 50

#: Admin bir martalik tuzatishda bera oladigan maksimal miqdor (suiiste’molni cheklash).
ADMIN_MAX_ADJUSTMENT = 10_000


@dataclass(frozen=True, slots=True)
class EarningRule:
    reason: CoinReason
    amount: int
    active: bool


#: Foydalanuvchiga ko‘rsatiladigan tanga olish qoidalari. `active=False` bo‘lganlari
#: hali ishga tushmagan va foydalanuvchiga ko‘rsatilmaydi.
EARNING_RULES: tuple[EarningRule, ...] = (
    EarningRule(CoinReason.SIGNUP_BONUS, SIGNUP_BONUS, active=True),
    EarningRule(CoinReason.BOOK_FINISHED, 30, active=False),
    EarningRule(CoinReason.DAILY_GOAL, 5, active=False),
    EarningRule(CoinReason.WEEKLY_GOAL, 20, active=False),
    EarningRule(CoinReason.QUALITY_REVIEW, 15, active=False),
    EarningRule(CoinReason.QUIZ, 10, active=False),
)


def signup_bonus_key(telegram_id: int) -> str:
    return f"signup_bonus:{telegram_id}"
