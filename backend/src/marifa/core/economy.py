"""Kitob tangalari va tajriba ballari (XP) iqtisodiyoti.

Tamoyillar:
* Tanga faqat tekshiriladigan foydali faoliyat uchun; har bir tranzaksiya ledger’da.
* Har bir mukofotning `idempotency_key`i bor — bir xil mukofot ikki marta berilmaydi.
* Faollik mukofotlari kunlik chegarada (`DAILY_EARN_CAP`) — inflyatsiya va “farm”ga qarshi.
* Kitob tugatish mukofoti faqat o‘qish dalili bo‘lsa (qaydlar yoki kamida 1 kun “o‘qiyapman”).
* Tangalar real pul emas va naqd pulga almashtirilmaydi.
"""

from __future__ import annotations

from dataclasses import dataclass

from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit

SIGNUP_BONUS = 50

#: Admin bir martalik tuzatishda bera oladigan maksimal miqdor (suiiste’molni cheklash).
ADMIN_MAX_ADJUSTMENT = 10_000

#: Faollik mukofotlarining kunlik yuqori chegarasi (tangada).
DAILY_EARN_CAP = 150
#: Kunlik chegaraga kiradigan sabablar. Ro‘yxatdan o‘tish, admin, oylik/yillik marra va
#: yutuqlar chegaraga kirmaydi — ular kamdan-kam va oldindan cheklangan.
CAPPED_REASONS = frozenset(
    {
        CoinReason.BOOK_FINISHED,
        CoinReason.DAILY_GOAL,
        CoinReason.WEEKLY_GOAL,
        CoinReason.DAILY_TASK,
        CoinReason.QUIZ,
        CoinReason.QUALITY_REVIEW,
    }
)

BOOK_FINISHED_COINS = 30
BOOK_FINISHED_XP = 50
#: Sahifa uchun XP (1 sahifa = 1 XP), kuniga ko‘pi bilan.
XP_PER_PAGE = 1
XP_PAGES_DAILY_CAP = 300
REVIEW_COINS = 15
REVIEW_HELPFUL_VOTES = 3
QUIZ_COINS = 10
QUIZ_MIN_CORRECT = 3
REFERRAL_COINS = 40
RECOMMENDED_BOOK_COINS = 10
RECOMMENDED_BOOK_XP = 20
REFERRAL_MONTHLY_LIMIT = 10


@dataclass(frozen=True, slots=True)
class GoalReward:
    reason: CoinReason
    coins: int
    xp: int
    #: Mukofot faqat “jiddiy” maqsad uchun: kuniga 1 sahifa qo‘yib tanga yig‘ib bo‘lmaydi.
    min_books: int | None
    min_pages: int


GOAL_REWARDS: dict[GoalPeriod, GoalReward] = {
    GoalPeriod.DAY: GoalReward(CoinReason.DAILY_GOAL, 5, 10, None, 10),
    GoalPeriod.WEEK: GoalReward(CoinReason.WEEKLY_GOAL, 20, 40, 1, 100),
    GoalPeriod.MONTH: GoalReward(CoinReason.MONTHLY_GOAL, 50, 100, 2, 300),
    GoalPeriod.YEAR: GoalReward(CoinReason.YEARLY_GOAL, 200, 300, 12, 3_000),
}


def goal_is_rewardable(period: GoalPeriod, unit: GoalUnit, target: int) -> bool:
    rule = GOAL_REWARDS[period]
    if unit is GoalUnit.BOOKS:
        return rule.min_books is not None and target >= rule.min_books
    return target >= rule.min_pages


@dataclass(frozen=True, slots=True)
class EarningRule:
    reason: CoinReason
    amount: str  # ko‘rsatiladigan miqdor: “30”, “2–5”, “marafon shartiga ko‘ra”
    active: bool


#: Foydalanuvchiga ko‘rsatiladigan tanga olish qoidalari (`active=False` — hali ishlamaydi).
EARNING_RULES: tuple[EarningRule, ...] = (
    EarningRule(CoinReason.SIGNUP_BONUS, str(SIGNUP_BONUS), active=True),
    EarningRule(CoinReason.BOOK_FINISHED, str(BOOK_FINISHED_COINS), active=True),
    EarningRule(CoinReason.DAILY_GOAL, str(GOAL_REWARDS[GoalPeriod.DAY].coins), active=True),
    EarningRule(CoinReason.WEEKLY_GOAL, str(GOAL_REWARDS[GoalPeriod.WEEK].coins), active=True),
    EarningRule(CoinReason.MONTHLY_GOAL, str(GOAL_REWARDS[GoalPeriod.MONTH].coins), active=True),
    EarningRule(CoinReason.YEARLY_GOAL, str(GOAL_REWARDS[GoalPeriod.YEAR].coins), active=True),
    EarningRule(CoinReason.DAILY_TASK, "2–5", active=True),
    EarningRule(CoinReason.ACHIEVEMENT, "20–250", active=True),
    EarningRule(CoinReason.QUALITY_REVIEW, str(REVIEW_COINS), active=True),
    EarningRule(CoinReason.QUIZ, str(QUIZ_COINS), active=True),
    EarningRule(CoinReason.REFERRAL, str(REFERRAL_COINS), active=True),
    EarningRule(CoinReason.RECOMMENDED_BOOK, str(RECOMMENDED_BOOK_COINS), active=True),
    EarningRule(CoinReason.MARATHON, "", active=True),
)


def signup_bonus_key(telegram_id: int) -> str:
    return f"signup_bonus:{telegram_id}"
