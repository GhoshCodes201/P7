import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import SearchHit, SearchResponse
from app.services import meili

DB_SEARCH = text(
    """
    SELECT
        'destination' AS source,
        'dest_' || d.id AS id,
        d.name AS title,
        d.kind AS kind,
        d.state AS subtitle,
        ST_Y(d.location::geometry) AS lat,
        ST_X(d.location::geometry) AS lon,
        '/guides/' || d.slug AS url
    FROM destinations d
    WHERE d.name ILIKE :pattern
    UNION ALL
    SELECT
        'osm',
        'osm_' || p.osm_type || p.osm_id,
        p.name,
        p.kind,
        NULL,
        ST_Y(p.location::geometry),
        ST_X(p.location::geometry),
        NULL
    FROM osm_pois p
    WHERE p.name ILIKE :pattern
    UNION ALL
    SELECT
        w.source,
        'wiki_' || w.id,
        w.title,
        'guide',
        w.lang,
        NULL,
        NULL,
        w.url
    FROM wiki_pages w
    WHERE w.title ILIKE :pattern
    ORDER BY title
    LIMIT :limit
    """
)


async def search(session: AsyncSession, query: str, limit: int) -> SearchResponse:
    cleaned = query.strip()
    if not cleaned:
        return SearchResponse(query=query, provider="postgres", hits=[])

    try:
        hits = await meili.search_places(cleaned, limit)
        if hits:
            return SearchResponse(query=cleaned, provider="meilisearch", hits=hits)
    except httpx.HTTPError:
        pass

    rows = (
        await session.execute(
            DB_SEARCH, {"pattern": f"%{cleaned}%", "limit": limit}
        )
    ).mappings().all()
    return SearchResponse(
        query=cleaned,
        provider="postgres",
        hits=[SearchHit(**dict(row)) for row in rows],
    )
