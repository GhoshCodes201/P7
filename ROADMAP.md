# ROADMAP

P7 ships in phases. Each phase is a version, a GitHub milestone, and a set of issues.
The source of truth is this file plus the matching milestone.

| Version | Phase | Focus | Status |
| --- | --- | --- | --- |
| v0.1.0 | Phase 0 | Foundation: monorepo, design tokens, base map, DB, Docker, CI | Complete |
| v0.2.0 | Phase 1 | Data & Geo: OSM/HOT/Wikivoyage ingest, Photon+Nominatim, search, POI DB | In progress |
| v0.3.0 | Phase 2 | Explore, destination guides, interactive map + GPS | Planned |
| v0.4.0 | Phase 3 | Smart trip planner (OR-Tools/OSRM/Valhalla) + budget calculator | Planned |
| v0.5.0 | Phase 4 | RAG assistant: ingestion, embeddings, LlamaIndex, citations | Planned |
| v0.6.0 | Phase 5 | Real-time + PWA: weather, transit, live GPS, offline, CoMaps hand-off | Planned |
| v1.0.0 | Phase 6 | Hardening & scale: load tests, observability, self-host tiles/routing | Planned |

## Phase 0 — Foundation (v0.1.0)
- [x] GitHub repo + phase/version tracking (milestones, issues)
- [x] npm workspaces + TypeScript + lint/format
- [x] Next.js web shell (App Router, Tailwind)
- [x] Design tokens + UI primitives (unslop-derived)
- [x] Vendor unslop skill + `design/DESIGN.md`
- [x] FastAPI skeleton + health endpoint
- [x] PostGIS + pgvector schema + init migration
- [x] Docker Compose local stack
- [x] Base MapLibre map (OpenFreeMap)
- [x] CI pipeline
- [x] Docs: README, ROADMAP, CONTRIBUTING, env example

## Phase 1 — Data & Geo (v0.2.0)
- [x] Ingest service scaffold (CLI, settings, run tracking, Docker)
- [x] OSM/HOT POI extract + normalization + PostGIS upsert
- [x] OSM place-node ingestion into `destinations` (city/town/village/hamlet)
- [x] Wikivoyage/Wikipedia content ingest with attribution metadata
- [x] Wikivoyage-to-destination linking
- [x] Meilisearch indexing + search API with Postgres fallback
- [x] Photon + Nominatim geocoding (optional Compose profile)
- [x] Destinations API + shared TypeScript types
- [x] Data licensing and coverage docs
- [ ] Run the full India ingest and publish coverage numbers

## Conventions
- Branch per issue: `phase-0/<short-slug>`.
- Commit style: `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`.
- Every phase ends with: docs updated, milestone closed, tag + release.
- The full master plan lives in [`plan.txt`](./plan.txt).
