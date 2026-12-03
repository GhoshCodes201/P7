import asyncio
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ingest.config import Settings

DOCUMENTS_SQL = """
SELECT
    'dest_' || d.id AS id,
    d.name AS title,
    COALESCE(d.summary, '') AS description,
    d.kind AS kind,
    COALESCE(d.state, '') AS subtitle,
    ST_Y(d.location::geometry) AS lat,
    ST_X(d.location::geometry) AS lon,
    'destination' AS source,
    '/guides/' || d.slug AS url
FROM destinations d
UNION ALL
SELECT
    'osm_' || p.osm_type || p.osm_id,
    p.name,
    '',
    p.kind,
    '',
    ST_Y(p.location::geometry),
    ST_X(p.location::geometry),
    'osm',
    ''
FROM osm_pois p
UNION ALL
SELECT
    'wiki_' || w.id,
    w.title,
    COALESCE(w.summary, ''),
    'guide',
    w.lang,
    NULL,
    NULL,
    w.source,
    w.url
FROM wiki_pages w
"""

SETTINGS = {
    "searchableAttributes": ["title", "description", "subtitle"],
    "filterableAttributes": ["kind", "source"],
    "sortableAttributes": ["title"],
    "rankingRules": [
        "words",
        "typo",
        "proximity",
        "attribute",
        "sort",
        "exactness",
    ],
}


def client_for(settings: Settings) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.meili_url,
        headers={"Authorization": f"Bearer {settings.meili_master_key}"},
        timeout=60,
    )


async def wait_for_task(client: httpx.AsyncClient, task_uid: int) -> None:
    for _ in range(120):
        response = await client.get(f"/tasks/{task_uid}")
        response.raise_for_status()
        task = response.json()
        status = task.get("status")
        if status == "succeeded":
            return
        if status in {"failed", "canceled"}:
            raise RuntimeError(f"Meilisearch task {task_uid} {status}: {task.get('error')}")
        await asyncio.sleep(1)
    raise RuntimeError(f"Meilisearch task {task_uid} did not finish in time")


async def ensure_index(client: httpx.AsyncClient, index: str) -> None:
    existing = await client.get(f"/indexes/{index}")
    if existing.status_code == 404:
        response = await client.post("/indexes", json={"uid": index, "primaryKey": "id"})
        if response.status_code == 202:
            await wait_for_task(client, response.json()["taskUid"])
        else:
            response.raise_for_status()
    else:
        existing.raise_for_status()

    response = await client.patch(f"/indexes/{index}/settings", json=SETTINGS)
    if response.status_code == 202:
        await wait_for_task(client, response.json()["taskUid"])
    else:
        response.raise_for_status()


async def collect_documents(session: AsyncSession) -> list[dict[str, Any]]:
    result = await session.execute(text(DOCUMENTS_SQL))
    return [dict(row) for row in result.mappings().all()]


async def index_places(
    session: AsyncSession, settings: Settings, batch_size: int = 500
) -> int:
    documents = await collect_documents(session)
    async with client_for(settings) as client:
        await ensure_index(client, settings.meili_index)
        for start in range(0, len(documents), batch_size):
            batch = documents[start : start + batch_size]
            response = await client.post(
                f"/indexes/{settings.meili_index}/documents",
                params={"primaryKey": "id"},
                json=batch,
            )
            if response.status_code == 202:
                await wait_for_task(client, response.json()["taskUid"])
            else:
                response.raise_for_status()
    return len(documents)
