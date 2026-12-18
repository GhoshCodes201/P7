"""Ingest every Indian district from Wikipedia and Wikidata.

Boundaries come from data/india_districts.json (generated from vardhan-maps,
which is derived from OpenStreetMap). This script resolves the matching
Wikipedia article, stores its plaintext, and pulls population/area from
Wikidata when available.

Run through the ingest image:
  docker compose --profile tools run --rm ingest python -m ingest.districts
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from ingest.config import settings

WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
USER_AGENT = settings.user_agent
TOKEN_WORDS = {"rural", "urban", "north", "south", "east", "west", "central"}
TITLE_ALIASES = {"Sharavasti": "Shravasti"}
BATCH_FULL = 20
BATCH_PROPS = 50


def slugify(value: str) -> str:
    value = value.lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "district"


def primary_title(name: str) -> str:
    return name if name.lower().endswith("district") else f"{name} district"


def is_disambiguation(text: str) -> bool:
    head = text[:500].lower()
    return (
        "may refer to" in head
        or "may refer" in head
        or "disambiguation" in head
    )


def token_terms(name: str) -> list[str]:
    return [
        term.lower()
        for term in re.findall(r"[A-Za-z]+", name)
        if term.lower() in TOKEN_WORDS
    ]


def usable_page(
    page: dict[str, Any], state: str | None, name: str, primary: str
) -> bool:
    text = page.get("extract") or ""
    if len(text) < 80 or is_disambiguation(text):
        return False
    title = page.get("title", "")
    combined = f"{title}\n{text}".lower()
    if title != primary:
        if state and state.lower() not in combined:
            return False
    terms = token_terms(name)
    if terms and not any(term in combined for term in terms):
        return False
    return True


async def get_json(
    client: httpx.AsyncClient,
    url: str,
    params: dict[str, Any],
    tries: int = 4,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(tries):
        try:
            response = await client.get(url, params=params)
            if response.status_code == 429 or response.status_code >= 500:
                last_error = RuntimeError(f"HTTP {response.status_code}")
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            response.raise_for_status()
            return response.json()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"request failed: {url}: {last_error}")


async def page_summary(
    client: httpx.AsyncClient, title: str
) -> dict[str, Any] | None:
    data = await get_json(
        client,
        WIKI_API,
        {
            "action": "query",
            "titles": title,
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "redirects": 1,
            "format": "json",
            "formatversion": 2,
        },
    )
    pages = data.get("query", {}).get("pages", [])
    if not pages:
        return None
    page = pages[0]
    if page.get("missing") or not page.get("extract"):
        return None
    if is_disambiguation(page["extract"]):
        return None
    return {
        "pageid": int(page["pageid"]),
        "title": page["title"],
        "summary": page["extract"],
        "extract": page["extract"],
    }


def score_candidate(
    page: dict[str, Any],
    state: str | None,
    name: str,
    primary: str,
) -> int:
    title = page.get("title", "")
    text = page.get("extract", "")
    combined = f"{title}\n{text}".lower()
    score = 0
    if title == primary:
        score += 10
    if title.lower().endswith("district"):
        score += 2
    if name.lower() in title.lower():
        score += 2
    if state and state.lower() in combined:
        score += 3
    if any(term in combined for term in token_terms(name)):
        score += 1
    if "list of districts" in title.lower() or "districts of" in title.lower():
        score -= 20
    if is_disambiguation(text):
        score -= 50
    return score


async def resolve_page(
    client: httpx.AsyncClient, name: str, state: str | None
) -> dict[str, Any] | None:
    title_name = TITLE_ALIASES.get(name, name)
    primary = primary_title(title_name)
    candidates = [primary, title_name]
    if state:
        candidates.append(f"{title_name}, {state}")

    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        page = await page_summary(client, candidate)
        if page and usable_page(page, state, name, primary):
            return page

    query = f"{title_name} district {state}" if state else f"{title_name} district"
    data = await get_json(
        client,
        WIKI_API,
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "formatversion": 2,
            "srlimit": 10,
        },
    )
    best: tuple[int, dict[str, Any]] | None = None
    for result in data.get("query", {}).get("search", []):
        title = result.get("title", "")
        if not title or title in seen:
            continue
        seen.add(title)
        page = await page_summary(client, title)
        if not page or not usable_page(page, state, name, primary):
            continue
        score = score_candidate(page, state, name, primary)
        if best is None or score > best[0]:
            best = (score, page)
    return best[1] if best else None


async def full_extract(client: httpx.AsyncClient, pageid: int) -> str:
    data = await get_json(
        client,
        WIKI_API,
        {
            "action": "query",
            "pageids": str(pageid),
            "prop": "extracts",
            "explaintext": 1,
            "format": "json",
            "formatversion": 2,
        },
    )
    pages = data.get("query", {}).get("pages", [])
    if not pages:
        return ""
    return pages[0].get("extract") or ""


def quantity(claims: dict[str, Any], property: str) -> int | None:
    values = claims.get(property) or []
    if not values:
        return None
    try:
        value = values[0]["mainsnak"]["datavalue"]["value"]
        amount = value.get("amount") if isinstance(value, dict) else None
        if amount is None:
            return None
        return int(str(amount).replace("+", "").replace(",", "").split(".")[0])
    except (KeyError, TypeError, ValueError):
        return None


async def fetch_facts(
    client: httpx.AsyncClient, pageid: int
) -> dict[str, Any]:
    props = await get_json(
        client,
        WIKI_API,
        {
            "action": "query",
            "pageids": str(pageid),
            "prop": "pageprops",
            "ppprop": "wikibase_item",
            "format": "json",
            "formatversion": 2,
        },
    )
    pages = props.get("query", {}).get("pages", [])
    if not pages:
        return {}
    qid = (pages[0].get("pageprops") or {}).get("wikibase_item")
    if not qid:
        return {}
    data = await get_json(
        client,
        WIKIDATA_API,
        {
            "action": "wbgetentities",
            "ids": qid,
            "props": "claims",
            "format": "json",
            "formatversion": 2,
        },
    )
    entity = (data.get("entities") or {}).get(qid) or {}
    claims = entity.get("claims") or {}
    facts: dict[str, Any] = {}
    population = quantity(claims, "P1082")
    area = quantity(claims, "P2046")
    if population is not None:
        facts["population"] = population
    if area is not None:
        facts["area_km2"] = area
    if population and area:
        facts["density_per_km2"] = round(population / area) if area else None
    facts["wikidata_qid"] = qid
    return facts


def unique_slugs(rows: list[dict[str, Any]]) -> dict[int, str]:
    slugs: dict[int, str] = {}
    used: set[str] = set()
    for index, row in enumerate(rows):
        base = slugify(row["name"])
        slug = base
        suffix = 2
        while slug in used:
            slug = f"{base}-{slugify(str(row.get('state') or suffix))}-{suffix}"
            suffix += 1
        used.add(slug)
        slugs[index] = slug
    return slugs


def build_row(
    row: dict[str, Any],
    page: dict[str, Any],
    body: str,
    facts: dict[str, Any],
    slug: str,
) -> dict[str, Any]:
    summary = (body or page.get("summary") or "")[:2500]
    title = page["title"]
    return {
        "slug": slug,
        "name": row["name"],
        "state": row.get("state"),
        "lat": row.get("lat"),
        "lon": row.get("lon"),
        "wikipedia_title": title,
        "wikipedia_url": "https://en.wikipedia.org/wiki/"
        + urllib.parse.quote(title.replace(" ", "_")),
        "summary": summary,
        "body": body or None,
        "facts": facts,
        "landscape": None,
        "landscape_confidence": None,
        "best_month": None,
        "best_month_confidence": None,
        "crowd_level": None,
        "crowd_confidence": None,
        "budget_band": None,
        "budget_confidence": None,
        "similar_slugs": [],
        "model_version": None,
        "fetched_at": datetime.now(UTC),
    }


async def start_run(session, source: str) -> int:
    result = await session.execute(
        text("INSERT INTO ingest_runs (source, status) VALUES (:source, 'running') RETURNING id"),
        {"source": source},
    )
    return int(result.scalar_one())


async def finish_run(session, run_id: int, status: str, stats: dict[str, Any]) -> None:
    await session.execute(
        text(
            "UPDATE ingest_runs SET status = :status, stats = CAST(:stats AS jsonb), "
            "finished_at = now() WHERE id = :id"
        ),
        {"id": run_id, "status": status, "stats": json.dumps(stats)},
    )


async def ingest(
    metadata_path: Path, limit: int, facts: bool, skip_existing: bool
) -> dict[str, Any]:
    rows = json.loads(metadata_path.read_text(encoding="utf-8"))
    if limit:
        rows = rows[:limit]
    slugs = unique_slugs(rows)
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    stats: dict[str, Any] = {
        "source_file": str(metadata_path),
        "planned": len(rows),
        "resolved": 0,
        "missing": [],
        "facts": 0,
        "upserted": 0,
    }
    async with session_factory() as session:
        run_id = await start_run(session, "districts")
        await session.commit()
        if skip_existing:
            existing_result = await session.execute(
                text("SELECT name, state FROM districts WHERE body IS NOT NULL")
            )
            existing = {(row[0], row[1]) for row in existing_result.all()}
            kept_rows = []
            kept_slugs = []
            for index, row in enumerate(rows):
                if (row["name"], row.get("state")) not in existing:
                    kept_rows.append(row)
                    kept_slugs.append(slugs[index])
            rows = kept_rows
            slugs = kept_slugs
            stats["planned"] = len(rows)
            print(f"skip_existing: {len(kept_rows)} remaining", flush=True)
        async with httpx.AsyncClient(
            timeout=30, headers={"User-Agent": USER_AGENT}, follow_redirects=True
        ) as client:
            for index, row in enumerate(rows, start=1):
                slug = slugs[index - 1]
                try:
                    page = await resolve_page(client, row["name"], row.get("state"))
                    if page is None:
                        stats["missing"].append(row["name"])
                        continue
                    body = await full_extract(client, page["pageid"])
                    facts_data = await fetch_facts(client, page["pageid"]) if facts else {}
                    upsert = build_row(row, page, body, facts_data, slug)
                    await session.execute(
                        text(
                            """
                            INSERT INTO districts (
                                slug, name, state, lat, lon, wikipedia_title,
                                wikipedia_url, summary, body, facts,
                                fetched_at, updated_at
                            ) VALUES (
                                :slug, :name, :state, :lat, :lon,
                                :wikipedia_title, :wikipedia_url, :summary, :body,
                                CAST(:facts AS jsonb), now(), now()
                            )
                            ON CONFLICT (slug) DO UPDATE SET
                                name = EXCLUDED.name,
                                state = EXCLUDED.state,
                                lat = EXCLUDED.lat,
                                lon = EXCLUDED.lon,
                                wikipedia_title = EXCLUDED.wikipedia_title,
                                wikipedia_url = EXCLUDED.wikipedia_url,
                                summary = EXCLUDED.summary,
                                body = EXCLUDED.body,
                                facts = EXCLUDED.facts,
                                fetched_at = now(),
                                updated_at = now()
                            """
                        ),
                        {
                            "slug": slug,
                            "name": upsert["name"],
                            "state": upsert["state"],
                            "lat": upsert["lat"],
                            "lon": upsert["lon"],
                            "wikipedia_title": upsert["wikipedia_title"],
                            "wikipedia_url": upsert["wikipedia_url"],
                            "summary": upsert["summary"],
                            "body": upsert["body"],
                            "facts": json.dumps(upsert["facts"]),
                        },
                    )
                    stats["resolved"] += 1
                    if facts_data:
                        stats["facts"] += 1
                    if index % 25 == 0:
                        await session.commit()
                        print(
                            f"{index}/{len(rows)} resolved={stats['resolved']} "
                            f"missing={len(stats['missing'])}",
                            flush=True,
                        )
                except Exception as exc:  # keep the run going; report at the end
                    stats["missing"].append(f"{row['name']} ({exc})")
                    print(f"ERROR {row['name']}: {exc}", file=sys.stderr, flush=True)
            await session.commit()
        stats["upserted"] = stats["resolved"]
        await finish_run(session, run_id, "succeeded", stats)
        await session.commit()
    await engine.dispose()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Indian district profiles")
    default = Path("/data/india_districts.json")
    if not default.exists():
        default = Path("data/india_districts.json")
    parser.add_argument("--metadata", type=Path, default=default)
    parser.add_argument("--limit", type=int, default=0, help="Limit rows (0 = all)")
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--no-facts", action="store_true")
    args = parser.parse_args()
    stats = asyncio.run(
        ingest(args.metadata, args.limit, not args.no_facts, args.skip_existing)
    )
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()