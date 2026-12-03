import httpx

from app.config import settings
from app.schemas import SearchHit


async def search_places(query: str, limit: int) -> list[SearchHit]:
    async with httpx.AsyncClient(
        base_url=settings.meili_url,
        headers={"Authorization": f"Bearer {settings.meili_master_key}"},
        timeout=5,
    ) as client:
        response = await client.post(
            f"/indexes/{settings.meili_index}/search",
            json={"q": query, "limit": limit},
        )
        response.raise_for_status()
        hits = response.json().get("hits", [])

    return [
        SearchHit(
            id=str(hit.get("id", "")),
            title=hit.get("title", ""),
            kind=hit.get("kind", "place"),
            subtitle=hit.get("subtitle") or None,
            lat=hit.get("lat"),
            lon=hit.get("lon"),
            source=hit.get("source", "meilisearch"),
            url=hit.get("url") or None,
        )
        for hit in hits
    ]
