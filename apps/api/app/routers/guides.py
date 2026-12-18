from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.repositories import destinations as repo
from app.schemas import GuideDetail

router = APIRouter(prefix="/api/v1/guides", tags=["guides"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[GuideDetail])
async def list_guides_endpoint(
    session: SessionDep,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None, max_length=120),
) -> list[GuideDetail]:
    return await repo.list_guides(session, limit, offset, q)


@router.get("/{slug}", response_model=GuideDetail)
async def get_guide_endpoint(slug: str, session: SessionDep) -> GuideDetail:
    guide = await repo.get_guide(session, slug)
    if guide is None:
        raise HTTPException(status_code=404, detail="Guide not found")
    return guide