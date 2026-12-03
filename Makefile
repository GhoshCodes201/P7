.PHONY: install dev web api db-up db-down logs test lint typecheck build

install:
	npm install

dev: db-up
	npm run dev

web:
	npm run dev

api:
	cd apps/api && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

db-up:
	docker compose up -d db redis meilisearch

db-down:
	docker compose down

logs:
	docker compose logs -f

test:
	cd apps/api && pytest

lint:
	npm run lint
	cd apps/api && ruff check .

typecheck:
	npm run typecheck

build:
	npm run build
