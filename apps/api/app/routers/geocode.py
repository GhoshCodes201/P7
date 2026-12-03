from fastapi import APIRouter, Query

from app.schemas import GeocodeResponse
from app.services.geocode import geocode as run_geocode

router = APIRouter(prefix="/api/v1", tags=["geocoding"])


@router.get("/geocode", response_model=GeocodeResponse)
async def geocode_place(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(5, ge=1, le=20),
) -> GeocodeResponse:
    results, provider = await run_geocode(q, limit)
    return GeocodeResponse(query=q, provider=provider, results=results)
