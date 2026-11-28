from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from marifa.api.deps import SessionDep
from marifa.api.schemas import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
async def liveness() -> HealthOut:
    return HealthOut(status="ok")


@router.get("/health/ready", response_model=HealthOut)
async def readiness(session: SessionDep) -> HealthOut:
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "database unavailable") from exc
    return HealthOut(status="ok", database="ok")
