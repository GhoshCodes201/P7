import httpx

from app.config import settings
from app.schemas import GeocodeResult


def _photon_results(payload: dict, limit: int) -> list[GeocodeResult]:
    results: list[GeocodeResult] = []
    for feature in payload.get("features", [])[:limit]:
        coordinates = feature.get("geometry", {}).get("coordinates") or []
        properties = feature.get("properties") or {}
        if len(coordinates) < 2:
            continue
        label = properties.get("label") or properties.get("name") or ""
        results.append(
            GeocodeResult(
                label=label,
                name=properties.get("name") or label,
                lat=float(coordinates[1]),
                lon=float(coordinates[0]),
                kind=properties.get("osm_value") or properties.get("type"),
                source="photon",
            )
        )
    return results


def _nominatim_results(payload: list[dict], limit: int) -> list[GeocodeResult]:
    results: list[GeocodeResult] = []
    for item in payload[:limit]:
        try:
            lat = float(item["lat"])
            lon = float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        label = item.get("display_name") or ""
        results.append(
            GeocodeResult(
                label=label,
                name=item.get("name") or label,
                lat=lat,
                lon=lon,
                kind=item.get("type"),
                source="nominatim",
            )
        )
    return results


async def geocode(query: str, limit: int) -> tuple[list[GeocodeResult], str]:
    headers = {"User-Agent": settings.user_agent}
    async with httpx.AsyncClient(headers=headers, timeout=5) as client:
        try:
            response = await client.get(
                f"{settings.photon_url}/api",
                params={"q": query, "limit": limit, "lang": "en"},
            )
            response.raise_for_status()
            results = _photon_results(response.json(), limit)
            if results:
                return results, "photon"
        except (httpx.HTTPError, ValueError):
            pass

        try:
            response = await client.get(
                f"{settings.nominatim_url}/search",
                params={
                    "q": query,
                    "format": "jsonv2",
                    "limit": limit,
                    "addressdetails": 0,
                },
            )
            response.raise_for_status()
            results = _nominatim_results(response.json(), limit)
            if results:
                return results, "nominatim"
        except (httpx.HTTPError, ValueError):
            pass

    return [], "unavailable"
