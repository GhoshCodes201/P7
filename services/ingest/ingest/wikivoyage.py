from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ingest.config import settings

SUMMARY_LIMIT = 600


def summarize(extract: str, limit: int = SUMMARY_LIMIT) -> str:
    for paragraph in extract.split("\n"):
        cleaned = paragraph.strip()
        if cleaned and not cleaned.startswith("=="):
            return cleaned[:limit]
    return ""


def api_url(lang: str) -> str:
    return f"https://{lang}.wikivoyage.org/w/api.php"


async def search_titles(
    client: httpx.AsyncClient, api: str, query: str, limit: int
) -> list[str]:
    response = await client.get(
        api,
        params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srnamespace": "0",
            "srlimit": limit,
            "format": "json",
            "formatversion": "2",
        },
    )
    response.raise_for_status()
    results = response.json().get("query", {}).get("search", [])
    return [item["title"] for item in results if item.get("title")]


async def fetch_pages(
    client: httpx.AsyncClient, api: str, titles: list[str]
) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    for start in range(0, len(titles), 20):
        chunk = titles[start : start + 20]
        response = await client.get(
            api,
            params={
                "action": "query",
                "prop": "extracts|info|revisions",
                "explaintext": "1",
                "inprop": "url",
                "rvprop": "ids",
                "titles": "|".join(chunk),
                "redirects": "1",
                "format": "json",
                "formatversion": "2",
            },
        )
        response.raise_for_status()
        pages.extend(response.json().get("query", {}).get("pages", []))
    return pages


def normalize_page(page: dict[str, Any], lang: str) -> dict[str, Any] | None:
    if page.get("missing") or not page.get("pageid"):
        return None

    revisions = page.get("revisions") or []
    revision = revisions[0].get("revid") if revisions else None
    extract = page.get("extract") or ""

    return {
        "source": "wikivoyage",
        "page_id": page["pageid"],
        "lang": lang,
        "title": page.get("title", ""),
        "url": page.get("fullurl", ""),
        "summary": summarize(extract),
        "body": extract,
        "revision": revision,
    }


async def load_pages(session: AsyncSession, pages: list[dict[str, Any]]) -> int:
    if not pages:
        return 0

    statement = text(
        """
        INSERT INTO wiki_pages
            (source, page_id, lang, title, url, summary, body, revision)
        VALUES
            (:source, :page_id, :lang, :title, :url, :summary, :body, :revision)
        ON CONFLICT (source, lang, page_id) DO UPDATE SET
            title = EXCLUDED.title,
            url = EXCLUDED.url,
            summary = EXCLUDED.summary,
            body = EXCLUDED.body,
            revision = EXCLUDED.revision,
            fetched_at = now()
        """
    )
    await session.execute(statement, pages)
    await session.commit()
    return len(pages)


async def link_pages(session: AsyncSession, lang: str = "en") -> int:
    result = await session.execute(
        text(
            """
            UPDATE wiki_pages AS w
            SET destination_id = d.id
            FROM destinations AS d
            WHERE w.destination_id IS NULL
              AND w.lang = :lang
              AND lower(w.title) = lower(d.name)
            """
        ),
        {"lang": lang},
    )
    await session.commit()
    return result.rowcount or 0


async def ingest_wikivoyage(
    session: AsyncSession, query: str, limit: int, lang: str = "en"
) -> int:
    api = api_url(lang)
    async with httpx.AsyncClient(
        headers={"User-Agent": settings.user_agent}, timeout=30
    ) as client:
        titles = await search_titles(client, api, query, limit)
        pages = await fetch_pages(client, api, titles)
        normalized = [
            page for page in (normalize_page(p, lang) for p in pages) if page is not None
        ]
    return await load_pages(session, normalized)
