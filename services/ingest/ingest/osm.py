import json
import re
import shutil
import subprocess
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

OSMIUM_FILTERS = [
    "nwr/place=city",
    "nwr/place=town",
    "nwr/place=village",
    "nwr/place=hamlet",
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

PLACE_KINDS = {
    "city": "city",
    "town": "town",
    "village": "village",
    "hamlet": "village",
}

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


@dataclass(slots=True)
class OsmPlace:
    osm_type: str
    osm_id: int
    name: str
    slug: str
    kind: str
    state: str | None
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
        if isinstance(raw, str):
            if "/" in raw:
                raw_type, raw_id = raw.split("/", 1)
            elif len(raw) > 1 and raw[0] in "nwr" and raw[1:].isdigit():
                raw_type, raw_id = raw[0], raw[1:]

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


def pick_place_name(props: dict[str, Any]) -> str | None:
    for key in ("name:en", "int_name", "name"):
        value = props.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def pick_state(props: dict[str, Any]) -> str | None:
    for key in ("is_in:state", "addr:state", "is_in:state_code"):
        value = props.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")
    return slug or "place"


def _point(feature: dict[str, Any]) -> tuple[float, float] | None:
    geometry = feature.get("geometry") or {}
    if geometry.get("type") != "Point":
        return None

    coordinates = geometry.get("coordinates") or []
    if len(coordinates) < 2:
        return None

    return float(coordinates[1]), float(coordinates[0])


def _identity_for(feature: dict[str, Any], props: dict[str, Any]) -> tuple[str, int] | None:
    identity = parse_osm_identity(props)
    if identity is not None:
        return identity

    feature_id = feature.get("id")
    if feature_id is None:
        return None
    return parse_osm_identity({"id": feature_id})


def normalize_feature(feature: dict[str, Any]) -> OsmPoi | None:
    point = _point(feature)
    if point is None:
        return None
    lat, lon = point

    props = feature.get("properties") or {}
    identity = _identity_for(feature, props)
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


def normalize_place(feature: dict[str, Any]) -> OsmPlace | None:
    point = _point(feature)
    if point is None:
        return None
    lat, lon = point

    props = feature.get("properties") or {}
    identity = _identity_for(feature, props)
    if identity is None:
        return None

    place = props.get("place")
    if not isinstance(place, str):
        return None
    kind = PLACE_KINDS.get(place)
    if kind is None:
        return None

    name = pick_place_name(props)
    if not name:
        return None

    return OsmPlace(
        osm_type=identity[0],
        osm_id=identity[1],
        name=name,
        slug=slugify(name),
        kind=kind,
        state=pick_state(props),
        lat=lat,
        lon=lon,
    )


def iter_raw_features(path: Path) -> Iterator[dict[str, Any]]:
    if path.suffix in {".geojsonseq", ".geojsonl", ".jsonl"}:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                cleaned = line.strip().lstrip("\x1e")
                if cleaned:
                    yield json.loads(cleaned)
        return

    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    yield from data.get("features", [])


def iter_pois(path: Path) -> Iterator[OsmPoi]:
    for feature in iter_raw_features(path):
        poi = normalize_feature(feature)
        if poi is not None:
            yield poi


def iter_places(path: Path) -> Iterator[OsmPlace]:
    for feature in iter_raw_features(path):
        place = normalize_place(feature)
        if place is not None:
            yield place


def extract_features(pbf_path: Path, workdir: Path) -> Path:
    if shutil.which("osmium") is None:
        raise RuntimeError(
            "osmium-tool is required. Install it or run ingest through Docker Compose."
        )

    workdir.mkdir(parents=True, exist_ok=True)
    filtered = workdir / "features.osm.pbf"
    geojson = workdir / "features.geojsonseq"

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
            "geojsonseq",
            "--add-unique-id=type_id",
            "--geometry-types=point",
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


async def load_places(
    session: AsyncSession, places: Iterable[OsmPlace], batch_size: int = 1000
) -> dict[str, int]:
    await session.execute(text("DROP TABLE IF EXISTS incoming_places"))
    await session.execute(
        text(
            """
            CREATE TEMP TABLE incoming_places (
                osm_type TEXT NOT NULL,
                osm_id BIGINT NOT NULL,
                name TEXT NOT NULL,
                slug TEXT NOT NULL,
                kind TEXT NOT NULL,
                state TEXT,
                lat DOUBLE PRECISION NOT NULL,
                lon DOUBLE PRECISION NOT NULL,
                PRIMARY KEY (osm_type, osm_id)
            ) ON COMMIT DROP
            """
        )
    )

    insert_statement = text(
        """
        INSERT INTO incoming_places (osm_type, osm_id, name, slug, kind, state, lat, lon)
        VALUES (:osm_type, :osm_id, :name, :slug, :kind, :state, :lat, :lon)
        """
    )

    total = 0
    batch: list[dict[str, Any]] = []
    for place in places:
        batch.append(asdict(place))
        total += 1
        if len(batch) >= batch_size:
            await session.execute(insert_statement, batch)
            batch = []
    if batch:
        await session.execute(insert_statement, batch)

    attached = await session.execute(
        text(
            """
            UPDATE destinations AS d
            SET osm_type = i.osm_type,
                osm_id = i.osm_id,
                location = ST_SetSRID(ST_MakePoint(i.lon, i.lat), 4326)::geography,
                kind = i.kind,
                state = COALESCE(i.state, d.state),
                updated_at = now()
            FROM (
                SELECT DISTINCT ON (lower(name)) *
                FROM incoming_places
                ORDER BY lower(name), osm_id
            ) AS i
            WHERE d.osm_type IS NULL
              AND lower(d.name) = lower(i.name)
            """
        )
    )

    upserted = await session.execute(
        text(
            """
            WITH ranked AS (
                SELECT
                    i.*,
                    row_number() OVER (PARTITION BY i.slug ORDER BY i.osm_id) AS rn
                FROM incoming_places AS i
            )
            INSERT INTO destinations (slug, name, kind, state, location, osm_type, osm_id)
            SELECT
                CASE
                    WHEN i.rn = 1 AND NOT EXISTS (
                        SELECT 1 FROM destinations AS d2 WHERE d2.slug = i.slug
                    )
                    THEN i.slug
                    ELSE i.slug || '-' || i.osm_type || i.osm_id
                END,
                i.name,
                i.kind,
                i.state,
                ST_SetSRID(ST_MakePoint(i.lon, i.lat), 4326)::geography,
                i.osm_type,
                i.osm_id
            FROM ranked AS i
            ON CONFLICT (osm_type, osm_id)
                WHERE osm_type IS NOT NULL AND osm_id IS NOT NULL
            DO UPDATE SET
                name = EXCLUDED.name,
                kind = EXCLUDED.kind,
                state = COALESCE(EXCLUDED.state, destinations.state),
                location = EXCLUDED.location,
                updated_at = now()
            """
        )
    )

    await session.commit()
    return {
        "places_seen": total,
        "attached": attached.rowcount or 0,
        "upserted": upserted.rowcount or 0,
    }
