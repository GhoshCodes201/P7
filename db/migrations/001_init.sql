-- P7 initial schema: extensions, core destination graph, and embeddings.
-- Runs automatically on first database boot via /docker-entrypoint-initdb.d.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Destinations (states, cities, sites) with geo point and search text.
CREATE TABLE IF NOT EXISTS destinations (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT 'place',
    state       TEXT,
    summary     TEXT,
    location    GEOGRAPHY(POINT, 4326),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS destinations_location_gix
    ON destinations USING GIST (location);
CREATE INDEX IF NOT EXISTS destinations_name_trgm_idx
    ON destinations USING GIN (name gin_trgm_ops);

-- Guides are long-form editorial content tied to a destination.
CREATE TABLE IF NOT EXISTS guides (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    destination_id  BIGINT REFERENCES destinations (id) ON DELETE SET NULL,
    slug            TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    body            TEXT NOT NULL DEFAULT '',
    published_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS guides_destination_idx ON guides (destination_id);

-- Embeddings power the RAG assistant. Dimension matches the chosen model.
CREATE TABLE IF NOT EXISTS document_embeddings (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_type TEXT NOT NULL,
    source_id   BIGINT,
    chunk       TEXT NOT NULL,
    embedding   VECTOR(1536),
    metadata    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS document_embeddings_hnsw_idx
    ON document_embeddings USING hnsw (embedding vector_cosine_ops);
