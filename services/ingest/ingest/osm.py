import json
import shutil
import subprocess
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

OSMIUM_FILTERS = [
    "nwr/tourism",
    "nwr/historic",
    "nwr/natural",
    "nwr/leisure=park",
    "nwr/leisure=garden",
    "nwr/leisure=nature_reserve",
    "nwr/amenity=restaurant",
    "nwr/amenity=cafe",
    "nwr/amenity=marketplace",
    "nwr/amenity=place_of_worship",
    "nwr/amenity=fuel",
    "nwr/amenity=hospital",
    "nwr/amenity=bus_station",
]

TAG_KINDS: list[tuple[str, dict[str, str], str]] = [
    (
        "tourism",
        {
            "attraction": "attraction",
            "museum": "museum",
            "viewpoint": "viewpoint",
            "hotel": "stay",
            "guest_house": "stay",
            "hostel": "stay",
            "camp_site": "stay",
            "information": "information",
            "zoo": "attraction",
            "theme_park": "attraction",
            "artwork": "artwork",
        },
        "tourism",
    ),
    (
        "historic",
        {
            "monument": "monument",
            "memorial": "memorial",
            "fort": "fort",
            "castle": "fort",
            "ruins": "ruins",
            "archaeological_site": "ruins",
            "temple": "worship",
        },
        "historic",
    ),
    (
        "natural",
        {
            "peak": "peak",
            "waterfall": "waterfall",
            "beach": "beach",
            "cave_entrance": "cave",
            "spring": "spring",
        },
        "nature",
    ),
    (
        "leisure",
        {"park": "park", "garden": "garden", "nature_reserve": "nature"},
        "nature",
    ),
    (
        "amenity",
        {
            "restaurant": "food",
            "cafe": "food",
            "marketplace": "market",
            "place_of_worship": "worship",
            "fuel": "fuel",
            "hospital": "health",
            "bus_station": "transport",
        },
        "amenity",
    ),
]

OSM_TYPE_MAP = {
    "node": "n",
    "way": "w",
    "relation": "r",
    "n": "n",
    "w": "w",
    "r": "r",
}


@dataclass(slots=True)
class OsmPoi:
    osm_type: str
    osm_id: int
    name: str
    name_local: str | None
    kind: str
    tags: dict[str, str]
    lat: float
    lon: float


def classify(props: dict[str, Any]) -> str | None:
    for key, values, default in TAG_KINDS:
        value = props.get(key)
        if isinstance(value, str) and value:
            return values.get(value, default)
    return None


def parse_osm_identity(props: dict[str, Any]) -> tuple[str, int] | None:
    raw_type = props.get("@type") or props.get("osm_type")
    raw_id = props.get("@id") or props.get("osm_id")

    if raw_type is None or raw_id is None:
        raw = props.get("id")
        if isinstance(raw, str) and "/" in raw:
            raw_type, raw_id = raw.split("/", 1)

    if raw_type is None or raw_id is None:
        return None

    osm_type = OSM_TYPE_MAP.get(str(raw_type).lower())
    if osm_type is None:
        return None

    try:
        osm_id = int(str(raw_id).lstrip("nwr"))
    except ValueError:
        return None

    return osm_type, osm_id


def pick_name(props: dict[str, Any]) -> tuple[str | None, str | None]:
    for key in ("name", "name:en", "int_name", "name:hi"):
        value = props.get(key)
        if isinstance(value, str) and value.strip():
            local = props.get("name:hi") if key == "name" else None
            return value.strip(), local.strip() if isinstance(local, str) else None
    return None, None


def normalize_feature(feature: dict[str, Any]) -> OsmPoi | None:
    geometry = feature.get("geometry") or {}
    if geometry.get("type") != "Point":
        return None

    coordinates = geometry.get("coordinates") or []
    if len(coordinates) < 2:
        return None
    lon, lat = float(coordinates[0]), float(coordinates[1])

    props = feature.get("properties") or {}
    identity = parse_osm_identity(props)
    if identity is None:
        return None

    name, name_local = pick_name(props)
    if not name:
        return None

    kind = classify(props)
    if kind is None:
        return None

    tags = {
        key: str(value)
        for key, value in props.items()
        if not key.startswith("@") and value not in (None, "")
    }

    return OsmPoi(
        osm_type=identity[0],
        osm_id=identity[1],
        name=name,
        name_local=name_local,
        kind=kind,
        tags=tags,
        lat=lat,
        lon=lon,
    )


def iter_geojson(path: Path) -> Iterator[OsmPoi]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    for feature in data.get("features", []):
        poi = normalize_feature(feature)
        if poi is not None:
            yield poi


def extract_pois(pbf_path: Path, workdir: Path) -> Path:
    if shutil.which("osmium") is None:
        raise RuntimeError(
            "osmium-tool is required. Install it or run ingest through Docker Compose."
        )

    workdir.mkdir(parents=True, exist_ok=True)
    filtered = workdir / "pois.osm.pbf"
    geojson = workdir / "pois.geojson"

    subprocess.run(
        [
            "osmium",
            "tags-filter",
            str(pbf_path),
            *OSMIUM_FILTERS,
            "-o",
            str(filtered),
            "--overwrite",
        ],
        check=True,
    )
    subprocess.run(
        [
            "osmium",
            "export",
            str(filtered),
            "-f",
            "geojson",
            "--add-unique-id=type_id",
            "-o",
            str(geojson),
            "--overwrite",
        ],
        check=True,
    )
    return geojson


async def load_pois(
    session: AsyncSession, pois: Iterable[OsmPoi], batch_size: int = 1000
) -> int:
    statement = text(
        """
        INSERT INTO osm_pois (osm_type, osm_id, name, name_local, kind, tags, location)
        VALUES (
            :osm_type,
            :osm_id,
            :name,
            :name_local,
            :kind,
            CAST(:tags AS jsonb),
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
        )
        ON CONFLICT (osm_type, osm_id) DO UPDATE SET
            name = EXCLUDED.name,
            name_local = EXCLUDED.name_local,
            kind = EXCLUDED.kind,
            tags = EXCLUDED.tags,
            location = EXCLUDED.location,
            updated_at = now()
        """
    )

    total = 0
    batch: list[dict[str, Any]] = []
    for poi in pois:
        row = asdict(poi)
        row["tags"] = json.dumps(poi.tags)
        batch.append(row)
        total += 1
        if len(batch) >= batch_size:
            await session.execute(statement, batch)
            batch = []

    if batch:
        await session.execute(statement, batch)

    await session.commit()
    return total
