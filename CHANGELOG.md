# Changelog

All notable changes to P7 are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Phase 1 ingest service: OSM POI extraction, Wikivoyage fetch, Meilisearch indexing,
  run tracking, and coverage reports.
- OSM place-node ingestion into `destinations` with slugging and seed merging.
- Wikivoyage-to-destination linking and a `link` ingest command.
- Streaming GeoJSONSeq export for large OSM extracts.
- Ingest schema for `osm_pois`, `wiki_pages`, and `ingest_runs`.
- API endpoints for destinations, search (Meilisearch + Postgres fallback), and geocoding.
- Optional Photon/Nominatim Compose profile and ingest tool profile.
- Shared `@p7/types` package and data licensing docs.

### Fixed
- Read top-level OSM GeoJSON feature IDs produced by `osmium export`.
- Use Meilisearch-safe document IDs and idempotent index creation.
- Export only OSM point features to keep the India ingest memory-efficient.
- Support rootless Podman via `COMPOSE="podman compose"` and SELinux volume labels.

## [0.1.0] - 2026-12-03
### Added
- Initial repository, master plan, phase/version tracking.
- Monorepo (npm workspaces), Next.js web shell, FastAPI skeleton.
- Design tokens and UI primitives derived from unslop.
- PostGIS + pgvector schema, Docker Compose local stack.
- Base MapLibre map using OpenFreeMap.
- CI pipeline.
