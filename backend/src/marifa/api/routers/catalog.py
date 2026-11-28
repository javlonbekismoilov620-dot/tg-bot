from __future__ import annotations

from fastapi import APIRouter

from marifa.api.deps import SessionDep
from marifa.api.schemas import CategoryOut
from marifa.services import users

router = APIRouter(prefix="/api/v1", tags=["catalog"])


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(session: SessionDep) -> list[CategoryOut]:
    categories = await users.list_active_categories(session)
    return [CategoryOut(id=c.id, slug=c.slug, name=c.name, emoji=c.emoji) for c in categories]
