import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def track_run(session: AsyncSession, source: str) -> AsyncIterator[dict[str, Any]]:
    row = await session.execute(
        text("INSERT INTO ingest_runs (source) VALUES (:source) RETURNING id"),
        {"source": source},
    )
    run_id = row.scalar_one()
    await session.commit()

    stats: dict[str, Any] = {}
    try:
        yield stats
    except Exception as exc:
        await session.rollback()
        await session.execute(
            text(
                "UPDATE ingest_runs "
                "SET status = 'failed', finished_at = now(), error = :error, stats = :stats "
                "WHERE id = :id"
            ),
            {"id": run_id, "error": str(exc)[:2000], "stats": json.dumps(stats)},
        )
        await session.commit()
        raise
    else:
        await session.execute(
            text(
                "UPDATE ingest_runs "
                "SET status = 'succeeded', finished_at = now(), stats = :stats "
                "WHERE id = :id"
            ),
            {"id": run_id, "stats": json.dumps(stats)},
        )
        await session.commit()
