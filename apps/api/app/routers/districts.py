from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.repositories import districts as repo
from app.schemas import DistrictDetail, DistrictOut

router = APIRouter(prefix="/api/v1/districts", tags=["districts"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[DistrictOut])
async def list_districts(
    session: SessionDep,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    q: str | None = None,
    state: str | None = None,
    landscape: str | None = None,
) -> list[DistrictOut]:
    return await repo.list_districts(session, limit, offset, q, state, landscape)


@router.get("/{slug}", response_model=DistrictDetail)
async def get_district(slug: str, session: SessionDep) -> DistrictDetail:
    district = await repo.get_district(session, slug)
    if district is None:
        raise HTTPException(status_code=404, detail="District not found")
    return district


@router.get("/{slug}/similar", response_model=list[DistrictOut])
async def get_similar(
    session: SessionDep,
    slug: str,
    limit: int = Query(5, ge=1, le=20),
) -> list[DistrictOut]:
    return await repo.get_similar(session, slug, limit=limit)