# P7 — India Travel Platform

[![CI](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml/badge.svg)](https://github.com/GhoshCodes201/P7/actions/workflows/ci.yml)

An interactive travel-platform project for India — from major cities down to the smallest towns.

**Features**
- Explore India with a full-screen 3D globe of all 787 districts (GPU hexes/points, metric filters, search, and a district panel)
- District-wide data and predictions: Wikipedia/Wikidata profiles for every district, with a trained model for landscape, best month, crowd, and budget
- Smart trip planner with draft day-by-day itineraries
- Travel budget calculator with currency conversion
- Detailed destination guides
- Interactive map with GPS

**Still in progress:** the RAG travel assistant with citations, route planning, and PWA/offline support. See [`ROADMAP.md`](./ROADMAP.md).

**Status:** The local MVP runs: Explore (including the full-screen 3D district globe), Guides, Budget, and Planner pages backed by the API. All 787 districts have Wikipedia/Wikidata profiles and model predictions; see [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md). The district model is a transparent pilot (TF-IDF + random forest with keyword-derived labels), not a production accuracy claim. Full RAG, routing, and offline support remain in progress.

**License:** This repository currently has no `LICENSE` file. Reuse and redistribution permissions have not been specified.

## 3D district map and district model

Open **http://localhost:3000/explore** for the full-screen 3D globe: 787 district
hexes and points, a metric switch (landscape, best month, crowd, budget), a
state filter, search, and a district panel with facts, predictions, similar
districts, and a Wikipedia link. The globe uses `react-globe.gl`/three and the
787 polygons in `apps/web/app/data/india_districts.json`.

The district data comes from `data/india_districts.json` (787 name/state/centroid
rows) and Wikipedia/Wikidata:

- `services/ingest/ingest/districts.py` resolves the Wikipedia article, stores
  the plaintext intro/body, and pulls population/area/density from Wikidata.
  It writes the `districts` table (migration `004_districts.sql`) and skips
  rows already present with `--skip-existing`.
- `services/ingest/ingest/train_districts.py` trains a TF-IDF (1–2 gram) +
  random-forest model per target and writes predictions, confidences, similar
  slugs, and the model version back to the table. The current metrics are in
  `data/models/district_model_metrics.json`.
- The API exposes `/api/v1/districts`, `/api/v1/districts/{slug}`, and
  `/api/v1/districts/{slug}/similar`; the web proxies `/api/v1` through
  `next.config.mjs` to `API_URL` (default `http://localhost:8000`).

Re-run the pipeline after changing the metadata or sources:

```bash
cd services/ingest
.venv/bin/python -m ingest.districts --metadata /path/to/india_districts.json --skip-existing
.venv/bin/python -m ingest.train_districts
```

The model is a transparent pilot: labels come from keyword rules in the Wikipedia
text, and the random forest is evaluated on a held-out split (accuracy
0.64–0.72 depending on target; macro F1 is lower because the labels are
imbalanced). It is not a production accuracy claim. Improving it needs reviewed
labels, more sources, and a stronger text model. Boundaries are a
best-effort Government-of-India-aligned depiction from vardhan-maps/OSM, not
survey-grade or official; attribution is required (ODbL for the data,
CC BY-SA for Wikipedia text). See [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
and [`docs/DATA.md`](./docs/DATA.md).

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
