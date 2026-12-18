# Data & Licensing

P7 is open-source-first and attribution-first. Every dataset we ingest must have a
clear license, a visible credit, and a repeatable ingest path. We do not scrape
sources that prohibit it, and we never train models on unlicensed content.

## Source inventory

| Source | License | Used for | Attribution |
| --- | --- | --- | --- |
| OpenStreetMap / HOT | ODbL 1.0 | POIs, places, map geometry | "© OpenStreetMap contributors" + ODbL link |
| Wikivoyage | CC BY-SA 4.0 | Destination guides, summaries | Page link + revision + CC BY-SA notice |
| Wikipedia | CC BY-SA 4.0 | Destination context | Page link + revision + CC BY-SA notice |
| Wikimedia Commons | CC BY-SA / per-file | Images (later phases) | File page + author + license |
| data.gov.in | GODL | Public datasets (later phases) | Dataset title + GODL notice |
| Photon | Apache-2.0 (service) | Geocoding | Service credit in docs |
| Nominatim | GPL-2.0 (service) | Geocoding fallback | Service credit in docs |
| OpenFreeMap | ODbL (OSM data) | Base map tiles | Map attribution control |
| Frankfurter | MIT (service) | Currency (later phases) | Service credit in docs |

AGPL/GPL tools (TREK, Open-Meteo, Firecrawl, Transitous, Nominatim, ORS) run as
isolated services and are never linked into P7's permissively licensed core.

## Rules

- **Attribution is part of the UI.** OSM credit stays in the map control and footer.
  Wiki content shows its source link and license wherever it is displayed.
- **Share-alike stays share-alike.** Wiki text is stored with its license and revision.
  Do not mix it into MIT-licensed code files.
- **Respect rate limits.** Ingest sends an identifying `User-Agent` and backs off on
  `429`/`5xx`. Geocoding uses local Photon first, then local Nominatim.
- **Reddit is approval-only.** No scraping, no bulk export, no model training.
- **No secrets or personal data** in fixtures, logs, or coverage reports.

## Ingest runs

Every pipeline writes to `ingest_runs` with status, timestamps, stats, and error.
OSM place nodes (`city/town/village/hamlet`) populate `destinations`; attractions,
food, stays, and other points populate `osm_pois`. Wikivoyage pages are linked to
destinations by title when possible.

Check coverage and recent runs with:

```bash
docker compose --profile tools run --rm ingest coverage
# rootless Podman: add COMPOSE="podman compose" to the make targets, or replace
# `docker compose` with `podman compose` above.
```

Coverage reports counts for destinations, OSM POIs, wiki pages, linked pages,
destination kinds, POI kinds, states, and the last ten runs. Publish the summary
in release notes once the India ingest has completed.

## Reproducing the data

```bash
mkdir -p data/osm
curl -L -o data/osm/india-latest.osm.pbf \
  https://download.geofabrik.de/asia/india-latest.osm.pbf

docker compose --profile tools run --rm ingest osm --pbf /data/osm/india-latest.osm.pbf
for q in India Rajasthan Kerala "Himachal Pradesh" "Tamil Nadu" Karnataka; do
  docker compose --profile tools run --rm ingest wikivoyage --query "$q" --limit 25
done
docker compose --profile tools run --rm ingest link
docker compose --profile tools run --rm ingest index
docker compose --profile tools run --rm ingest coverage
```

See [`services/ingest/README.md`](../services/ingest/README.md) for local usage.
