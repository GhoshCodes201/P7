from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

COUNTS = {
    "destinations": "SELECT count(*) FROM destinations",
    "osm_pois": "SELECT count(*) FROM osm_pois",
    "wiki_pages": "SELECT count(*) FROM wiki_pages",
    "wiki_linked": "SELECT count(*) FROM wiki_pages WHERE destination_id IS NOT NULL",
    "ingest_runs": "SELECT count(*) FROM ingest_runs",
}

POI_KINDS = "SELECT kind, count(*) FROM osm_pois GROUP BY kind ORDER BY count(*) DESC"
DESTINATION_KINDS = (
    "SELECT kind, count(*) FROM destinations GROUP BY kind ORDER BY count(*) DESC"
)
STATES = (
    "SELECT state, count(*) FROM destinations "
    "WHERE state IS NOT NULL GROUP BY state ORDER BY count(*) DESC"
)
RUNS = (
    "SELECT source, status, finished_at, stats FROM ingest_runs "
    "ORDER BY started_at DESC LIMIT 10"
)


async def collect_coverage(session: AsyncSession) -> dict[str, Any]:
    coverage: dict[str, Any] = {
        "counts": {},
        "destination_kinds": {},
        "poi_kinds": {},
        "states": {},
    }

    for name, query in COUNTS.items():
        coverage["counts"][name] = (await session.execute(text(query))).scalar_one()

    for kind, count in (await session.execute(text(DESTINATION_KINDS))).all():
        coverage["destination_kinds"][kind] = count

    for kind, count in (await session.execute(text(POI_KINDS))).all():
        coverage["poi_kinds"][kind] = count

    for state, count in (await session.execute(text(STATES))).all():
        coverage["states"][state] = count

    coverage["recent_runs"] = [
        {
            "source": source,
            "status": status,
            "finished_at": finished_at.isoformat() if finished_at else None,
            "stats": stats,
        }
        for source, status, finished_at, stats in (await session.execute(text(RUNS))).all()
    ]
    return coverage
