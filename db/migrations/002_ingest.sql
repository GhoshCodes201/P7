-- Phase 1 ingest tables: raw OSM POIs, Wikimedia pages, and pipeline runs.

CREATE TABLE IF NOT EXISTS ingest_runs (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source      TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'running'
                CHECK (status IN ('running', 'succeeded', 'failed')),
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    stats       JSONB NOT NULL DEFAULT '{}'::jsonb,
    error       TEXT
);

CREATE INDEX IF NOT EXISTS ingest_runs_source_idx
    ON ingest_runs (source, started_at DESC);

-- Normalized points of interest extracted from OSM/HOT.
CREATE TABLE IF NOT EXISTS osm_pois (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    osm_type    TEXT NOT NULL,
    osm_id      BIGINT NOT NULL,
    name        TEXT NOT NULL,
    name_local  TEXT,
    kind        TEXT NOT NULL,
    tags        JSONB NOT NULL DEFAULT '{}'::jsonb,
    location    GEOGRAPHY(POINT, 4326) NOT NULL,
    source      TEXT NOT NULL DEFAULT 'osm',
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (osm_type, osm_id)
);

CREATE INDEX IF NOT EXISTS osm_pois_location_gix
    ON osm_pois USING GIST (location);
CREATE INDEX IF NOT EXISTS osm_pois_name_trgm_idx
    ON osm_pois USING GIN (name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS osm_pois_kind_idx ON osm_pois (kind);

-- Wikivoyage / Wikipedia content with attribution metadata.
CREATE TABLE IF NOT EXISTS wiki_pages (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source          TEXT NOT NULL,
    page_id         BIGINT NOT NULL,
    lang            TEXT NOT NULL DEFAULT 'en',
    title           TEXT NOT NULL,
    url             TEXT NOT NULL,
    summary         TEXT,
    body            TEXT,
    license         TEXT NOT NULL DEFAULT 'CC BY-SA 4.0',
    revision        BIGINT,
    destination_id  BIGINT REFERENCES destinations (id) ON DELETE SET NULL,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source, lang, page_id)
);

CREATE INDEX IF NOT EXISTS wiki_pages_destination_idx ON wiki_pages (destination_id);
CREATE INDEX IF NOT EXISTS wiki_pages_title_trgm_idx
    ON wiki_pages USING GIN (title gin_trgm_ops);
