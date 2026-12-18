# P7 — India Travel Platform

[![CI](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml/badge.svg)](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml)

An interactive travel-platform project for India — from major cities down to the smallest towns.

**Features**
- Explore India with search and an interactive map
- Smart trip planner with draft day-by-day itineraries
- Travel budget calculator with currency conversion
- Detailed destination guides
- Interactive map with GPS

**Still in progress:** full India-wide data ingest, the RAG travel assistant with citations, route planning, and PWA/offline support. See [`ROADMAP.md`](./ROADMAP.md).

**Status:** The local MVP runs: Explore, Guides, Budget, and Planner pages backed by the API and a seeded dataset (6 destinations, 3 guides). Full India-wide data coverage and publication remain in progress.

**License:** This repository currently has no `LICENSE` file. Reuse and redistribution permissions have not been specified.

## Current web prototype

![P7's current landing-page prototype running locally](docs/screenshots/p7-homepage.png)

The image shows the landing page. Explore, Guides, Budget, and Planner are implemented against the API and seed data; full India-wide coverage, RAG, routing, and offline support are still in progress.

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
make dev                      # DB, migrations, seed, API, then web on :3000
```

That starts Postgres/PostGIS/pgvector, Redis, Meilisearch, applies the migrations and seed data, builds/starts the API on http://localhost:8000 (docs at /docs), and runs the web app on http://localhost:3000.

Run `npm install` once for the web/UI dependencies. Checks: `npm run lint`,
`npm run typecheck`, `npm run build`, and `make test`.

Individual pieces:

```bash
make db-up                    # start the database/Redis/Meilisearch stack
make migrate                  # apply SQL migrations to an existing volume
make seed                     # load a few sample destinations and guides
docker compose up -d api      # API only
npm run dev                   # web only
```

API without Docker:

```bash
cd apps/api
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload
```

Web dev server: `npm run dev` (http://localhost:3000). Checks: `npm run lint`,
`npm run typecheck`, `npm run build`, and `make test`.

With rootless Podman instead of Docker:

```bash
systemctl --user start podman.socket
make db-up COMPOSE="podman compose"
```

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
