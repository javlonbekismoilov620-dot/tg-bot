from __future__ import annotations

from aiogram.filters import Filter
from aiogram.types import TelegramObject

from marifa.core.enums import UserRole
from marifa.db.models import User


class OnboardedFilter(Filter):
    """Faqat ro‘yxatdan to‘liq o‘tgan foydalanuvchilar uchun."""

    async def __call__(self, event: TelegramObject, user: User | None = None) -> bool:
        return user is not None and user.is_onboarded


class RoleFilter(Filter):
    """RBAC: foydalanuvchi roli kamida `minimum` bo‘lishi kerak."""

    def __init__(self, minimum: UserRole) -> None:
        self.minimum = minimum

    async def __call__(self, event: TelegramObject, user: User | None = None) -> bool:
        return user is not None and not user.is_blocked and user.role_enum.at_least(self.minimum)
