# P7 — India Travel Platform

An open-source, interactive travel platform for India — from major cities down to the smallest towns.

**Planned features**
- Explore India
- Smart trip planner
- Travel budget calculator
- Detailed destination guides
- Interactive India map with real-time GPS
- RAG travel assistant with citations

**Planned stack:** Next.js 15 + FastAPI + PostgreSQL/PostGIS/pgvector, MapLibre + OpenStreetMap, open-source-first (see [`plan.txt`](./plan.txt)).

**Status:** Phase 0 foundation complete. The full master plan lives in [`plan.txt`](./plan.txt).

## Structure

```
apps/web       Next.js 15 web app (App Router, Tailwind v4)
apps/api       FastAPI service
packages/ui    Shared tokens and UI primitives
db/migrations  PostGIS + pgvector init schema
infra/db       Postgres image with PostGIS + pgvector
design         Design direction and redline rules
.agents/skills Vendored unslop design skill (CC BY 4.0)
```

## Getting started

```bash
npm install                     # web + ui dependencies
make db-up                      # Postgres/PostGIS/pgvector, Redis, Meilisearch
docker compose up -d api        # API on http://localhost:8000 (docs at /docs)

cd apps/api                     # API without Docker
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload
```

Web dev server: `npm run dev` (http://localhost:3000). Checks: `npm run lint`,
`npm run typecheck`, `npm run build`, and `make test`.

## Design

The frontend design process uses [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)) as a design layer and review gate, licensed under CC BY 4.0. Attribution is retained in this repository. See [`design/DESIGN.md`](./design/DESIGN.md).
