from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas import SearchResponse
from app.services.search import search as run_search

router = APIRouter(prefix="/api/v1", tags=["search"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/search", response_model=SearchResponse)
async def search_places(
    session: SessionDep,
    q: str = Query(..., min_length=1, max_length=120),
    limit: int = Query(20, ge=1, le=50),
) -> SearchResponse:
    return await run_search(session, q, limit)
