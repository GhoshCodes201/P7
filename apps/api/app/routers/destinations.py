from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.repositories import destinations as repo
from app.schemas import DestinationDetail, DestinationOut

router = APIRouter(prefix="/api/v1/destinations", tags=["destinations"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=list[DestinationOut])
async def list_destinations(
    session: SessionDep,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None, max_length=120),
) -> list[DestinationOut]:
    return await repo.list_destinations(session, limit, offset, q)


@router.get("/{slug}", response_model=DestinationDetail)
async def get_destination(slug: str, session: SessionDep) -> DestinationDetail:
    destination = await repo.get_destination(session, slug)
    if destination is None:
        raise HTTPException(status_code=404, detail="Destination not found")
    return destination
