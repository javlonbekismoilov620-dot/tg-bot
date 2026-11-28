"""Admin: foydalanuvchilarni qidirish, cheklash va rollar. Qoidalar:

* O‘zingizga va o‘zingizdan yuqori yoki teng roldagilarga amal qilib bo‘lmaydi.
* Rollarni faqat superadmin beradi; superadmin roli faqat `ADMIN_IDS` orqali (konfiguratsiya).
* Har bir amal audit jurnaliga yoziladi.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.core.enums import AuditAction, UserRole
from marifa.db.models import AuditLog, CoinTransaction, ShelfEntry, ShelfStatus, User
from marifa.services import audit
from marifa.services.admin_catalog import PAGE_SIZE, AdminPage, _like
from marifa.services.exceptions import InvalidInputError

ASSIGNABLE_ROLES = (UserRole.USER, UserRole.MODERATOR, UserRole.ADMIN)


class PermissionDenied(InvalidInputError):
    """Amalni bajarishga huquq yetmaydi (API’da 403)."""


async def search_users(session: AsyncSession, *, query: str = "", page: int = 0) -> AdminPage[User]:
    stmt = select(User)
    text = query.strip().lstrip("@")
    if text:
        conditions = [User.display_name.ilike(_like(text)), User.username.ilike(_like(text))]
        if text.isdigit():
            conditions += [User.telegram_id == int(text), User.id == int(text)]
        stmt = stmt.where(or_(*conditions))
    total = int(await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(page, 0), pages - 1)
    rows = await session.execute(
        stmt.order_by(User.id.desc()).offset(page * PAGE_SIZE).limit(PAGE_SIZE)
    )
    return AdminPage(items=list(rows.scalars()), page=page, pages=pages, total=total)


@dataclass(frozen=True, slots=True)
class UserDetail:
    user: User
    books_finished: int
    transactions: Sequence[CoinTransaction]
    audit: Sequence[AuditLog]


async def user_detail(session: AsyncSession, user_id: int) -> UserDetail | None:
    user = await session.get(User, user_id)
    if user is None:
        return None
    finished = await session.scalar(
        select(func.count())
        .select_from(ShelfEntry)
        .where(ShelfEntry.user_id == user_id, ShelfEntry.status == ShelfStatus.FINISHED)
    )
    transactions = await session.execute(
        select(CoinTransaction)
        .where(CoinTransaction.user_id == user_id)
        .order_by(CoinTransaction.id.desc())
        .limit(10)
    )
    history = await session.execute(
        select(AuditLog)
        .where(AuditLog.target_type == "user", AuditLog.target_id == str(user_id))
        .order_by(AuditLog.id.desc())
        .limit(10)
    )
    return UserDetail(
        user=user,
        books_finished=int(finished or 0),
        transactions=list(transactions.scalars()),
        audit=list(history.scalars()),
    )


def _check_target(actor: User, target: User) -> None:
    if actor.id == target.id:
        raise PermissionDenied("cannot act on yourself")
    if target.role_enum.at_least(actor.role_enum):
        raise PermissionDenied("target role is not lower")


async def set_blocked(
    session: AsyncSession, *, actor: User, user_id: int, blocked: bool, reason: str | None = None
) -> User:
    target = await session.get(User, user_id, with_for_update=True)
    if target is None:
        raise InvalidInputError("user not found")
    _check_target(actor, target)
    if blocked and not (reason or "").strip():
        raise InvalidInputError("reason is required")
    target.is_blocked = blocked
    target.blocked_reason = (reason or "").strip()[:500] if blocked else None
    await audit.record(
        session,
        AuditAction.USER_BLOCKED if blocked else AuditAction.USER_UNBLOCKED,
        actor_id=actor.id, target_type="user", target_id=user_id,
        meta={"reason": target.blocked_reason} if blocked else {},
    )  # fmt: skip
    await session.flush()
    return target


async def set_role(session: AsyncSession, *, actor: User, user_id: int, role: UserRole) -> User:
    if actor.role_enum is not UserRole.SUPERADMIN:
        raise PermissionDenied("only superadmin grants roles")
    if role not in ASSIGNABLE_ROLES:
        raise PermissionDenied("superadmin role is configured via ADMIN_IDS")
    target = await session.get(User, user_id, with_for_update=True)
    if target is None:
        raise InvalidInputError("user not found")
    _check_target(actor, target)
    previous = target.role
    target.role = role.value
    await audit.record(
        session, AuditAction.ROLE_GRANTED, actor_id=actor.id, target_type="user", target_id=user_id,
        meta={"from": previous, "to": role.value},
    )  # fmt: skip
    await session.flush()
    return target


async def audit_page(
    session: AsyncSession, *, page: int = 0
) -> AdminPage[tuple[AuditLog, str | None]]:
    total = int(await session.scalar(select(func.count(AuditLog.id))) or 0)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(page, 0), pages - 1)
    rows = await session.execute(
        select(AuditLog, func.coalesce(User.display_name, User.first_name))
        .outerjoin(User, User.id == AuditLog.actor_id)
        .order_by(AuditLog.id.desc())
        .offset(page * PAGE_SIZE)
        .limit(PAGE_SIZE)
    )
    return AdminPage(
        items=[(log, name) for log, name in rows.all()], page=page, pages=pages, total=total
    )
