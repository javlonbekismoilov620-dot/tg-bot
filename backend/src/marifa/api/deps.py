"""FastAPI bog‘liqliklari: DB sessiya va Telegram initData orqali autentifikatsiya."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.api.telegram_auth import InitData, InitDataError, verify_init_data
from marifa.config import Settings
from marifa.core.enums import UserRole
from marifa.db.models import User
from marifa.services.users import TelegramProfile, sync_telegram_user


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessionmaker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        await session.commit()


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@dataclass(frozen=True, slots=True)
class CurrentUser:
    user: User
    init_data: InitData


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "tma"},
    )


async def _check_rate_limit(request: Request, telegram_id: int) -> None:
    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        return
    if await limiter.hit(f"api:{telegram_id}") > limiter.limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="too many requests",
            headers={"Retry-After": str(request.app.state.settings.api_rate_limit_window_seconds)},
        )


async def get_current_user(
    request: Request,
    settings: SettingsDep,
    session: SessionDep,
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    """`Authorization: tma <initData>` sarlavhasini tekshiradi."""
    if not authorization:
        raise _unauthorized("missing authorization")
    scheme, _, raw = authorization.partition(" ")
    if scheme.lower() != "tma" or not raw:
        raise _unauthorized("unsupported authorization scheme")
    try:
        init_data = verify_init_data(
            raw.strip(),
            settings.bot_token.get_secret_value(),
            max_age_seconds=settings.init_data_ttl_seconds,
        )
    except InitDataError as exc:
        raise _unauthorized("invalid init data") from exc

    tg = init_data.user
    await _check_rate_limit(request, tg.id)
    result = await sync_telegram_user(
        session,
        TelegramProfile(
            telegram_id=tg.id,
            first_name=tg.first_name,
            last_name=tg.last_name,
            username=tg.username,
            language_code=tg.language_code,
        ),
        admin_ids=settings.admin_ids,
    )
    if result.user.is_blocked:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="account restricted")
    return CurrentUser(user=result.user, init_data=init_data)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


async def get_optional_user(
    request: Request,
    settings: SettingsDep,
    session: SessionDep,
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser | None:
    """Ochiq endpointlar uchun: sarlavha yo‘q bo‘lsa — mehmon; noto‘g‘ri bo‘lsa — 401."""
    if not authorization:
        return None
    return await get_current_user(request, settings, session, authorization)


OptionalUserDep = Annotated[CurrentUser | None, Depends(get_optional_user)]


def require_role(minimum: UserRole):  # type: ignore[no-untyped-def]
    """RBAC bog‘liqligi: `Depends(require_role(UserRole.ADMIN))`."""

    async def _check(current: CurrentUserDep) -> CurrentUser:
        if not current.user.role_enum.at_least(minimum):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
        return current

    return _check
