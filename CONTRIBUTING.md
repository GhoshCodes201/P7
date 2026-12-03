# Contributing to P7

## Setup
```bash
npm install                 # web + ui workspaces
cd apps/api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

## Run
```bash
docker compose up -d db redis meilisearch   # local services
npm run dev                                 # web on :3000
cd apps/api && uvicorn app.main:app --reload # api on :8000
```

## Checks
```bash
npm run lint
npm run typecheck
cd apps/api && ruff check . && pytest
```

## Workflow
- One issue per branch: `phase-0/<short-slug>`.
- Conventional commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`).
- Update `ROADMAP.md` and the matching GitHub milestone as work lands.
- Never commit secrets. Use `.env` (gitignored), copy from `.env.example`.

## Design
Frontend design follows the vendored [unslop](https://github.com/heydamir/unslop) process.
See `design/DESIGN.md` and `design/screens/`. unslop is CC BY 4.0 by Damir Sokolovsky.
