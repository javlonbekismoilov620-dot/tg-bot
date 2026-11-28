from __future__ import annotations


class DomainError(Exception):
    """Biznes-qoida buzilganda ko‘tariladigan bazaviy xato."""


class InsufficientCoinsError(DomainError):
    def __init__(self, balance: int, required: int) -> None:
        super().__init__(f"insufficient coins: balance={balance}, required={required}")
        self.balance = balance
        self.required = required


class InvalidInputError(DomainError):
    pass


class AlreadyOnboardedError(DomainError):
    pass


class UserNotFoundError(DomainError):
    pass
