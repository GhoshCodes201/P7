# P7 ingest

Data pipelines that feed PostGIS, pgvector, and Meilisearch.

## Sources

| Source | License | Notes |
| --- | --- | --- |
| OpenStreetMap / HOT | ODbL 1.0 | Attribution required. Keep derived data open. |
| Wikivoyage / Wikipedia | CC BY-SA 4.0 | Attribution and share-alike for content. |
| data.gov.in | GODL | Attribution required. |

See [`docs/DATA.md`](../../docs/DATA.md) for the full policy.

## Commands

Run through Docker (includes `osmium-tool`):

```bash
# 1. Download an India extract (Geofabrik or HOT export)
mkdir -p data/osm
curl -L -o data/osm/india-latest.osm.pbf \
  https://download.geofabrik.de/asia/india-latest.osm.pbf

# 2. Extract and load places + POIs
docker compose --profile tools run --rm ingest osm --pbf /data/osm/india-latest.osm.pbf

# 3. Fetch Wikivoyage pages for a topic
docker compose --profile tools run --rm ingest wikivoyage --query "Rajasthan" --limit 50

# 4. Re-link wiki pages to destinations after more place data lands
docker compose --profile tools run --rm ingest link

# 5. Build the Meilisearch index
docker compose --profile tools run --rm ingest index

# 6. Report coverage
docker compose --profile tools run --rm ingest coverage
```

Locally, install `osmium-tool` and use a virtualenv:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m ingest coverage
```

## Tests

```bash
.venv/bin/ruff check .
.venv/bin/pytest
```
