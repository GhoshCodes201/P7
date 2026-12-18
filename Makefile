.PHONY: install dev web api db-up db-down migrate seed logs test lint typecheck build ingest-osm ingest-wiki index coverage

PBF ?= /data/osm/india-latest.osm.pbf
QUERY ?= India

install:
	npm install

dev: migrate seed
	@docker compose up -d --build api
	npm run dev

web:
	npm run dev

api:
	cd apps/api && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

db-up:
	docker compose up -d db redis meilisearch

db-down:
	docker compose down

migrate: db-up
	@for f in db/migrations/*.sql; do \
		echo "Applying $$f"; \
		docker compose exec -T db psql -U $${POSTGRES_USER:-p7} -d $${POSTGRES_DB:-p7} < $$f; \
	done

seed: db-up
	docker compose exec -T db psql -U $${POSTGRES_USER:-p7} -d $${POSTGRES_DB:-p7} < db/seeds/dev.sql

logs:
	docker compose logs -f

test:
	cd apps/api && pytest
	cd services/ingest && pytest

lint:
	npm run lint
	cd apps/api && ruff check .
	cd services/ingest && ruff check .

typecheck:
	npm run typecheck

build:
	npm run build

ingest-osm:
	docker compose --profile tools run --rm ingest osm --pbf $(PBF)

ingest-wiki:
	docker compose --profile tools run --rm ingest wikivoyage --query "$(QUERY)"

index:
	docker compose --profile tools run --rm ingest index

coverage:
	docker compose --profile tools run --rm ingest coverage
