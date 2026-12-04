# P7 — India Travel Platform

[![CI](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml/badge.svg)](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml)

An interactive travel-platform project for India — from major cities down to the smallest towns.

**Planned features**
- Explore India
- Smart trip planner
- Travel budget calculator
- Detailed destination guides
- Interactive India map with real-time GPS
- RAG travel assistant with citations

**Planned stack:** Next.js 15 + FastAPI + PostgreSQL/PostGIS/pgvector, MapLibre + OpenStreetMap (see [`plan.txt`](./plan.txt)).

**Status:** Early development. The foundation and initial ingestion/search components are in place; full India data coverage and publication remain in progress. See [`ROADMAP.md`](./ROADMAP.md) for tracked work.

**License:** This repository currently has no `LICENSE` file. Reuse and redistribution permissions have not been specified.

## Current web prototype

![P7's current landing-page prototype running locally](docs/screenshots/p7-homepage.png)

The image shows the current frontend prototype only. P7 is early development; the planned itinerary, budget, GPS, and full-coverage features are not represented as completed functionality.

## Repository structure

```
apps/web       Next.js 15 web app (App Router, Tailwind v4)
apps/api       FastAPI service
packages/ui    Shared tokens and UI primitives
packages/types Shared TypeScript API types
services/ingest OSM, Wikivoyage, and Meilisearch pipelines
db/migrations  PostGIS + pgvector init schema
db/seeds       Development seed data
infra/db       Postgres image with PostGIS + pgvector
design         Design direction and redline rules
docs           Data licensing and coverage
.agents/skills Vendored unslop design skill (CC BY 4.0)
```

## Getting started

```bash
npm install                     # web + ui dependencies
make db-up                      # Postgres/PostGIS/pgvector, Redis, Meilisearch
make migrate                    # apply SQL migrations to an existing volume
make seed                       # load a few sample destinations and guides
docker compose up -d api        # API on http://localhost:8000 (docs at /docs)

cd apps/api                     # API without Docker
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload
```

Web dev server: `npm run dev` (http://localhost:3000). Checks: `npm run lint`,
`npm run typecheck`, `npm run build`, and `make test`.

## Data

Ingest OSM POIs, Wikivoyage pages, and the Meilisearch index:

```bash
make ingest-osm      # requires data/osm/india-latest.osm.pbf
make ingest-wiki QUERY="Rajasthan"
make index
make coverage
```

Licensing and attribution rules live in [`docs/DATA.md`](./docs/DATA.md).

## Design

The frontend design process uses [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)) as a design layer and review gate, licensed under CC BY 4.0. Attribution is retained in this repository. See [`design/DESIGN.md`](./design/DESIGN.md).
