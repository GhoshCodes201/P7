-- District intelligence: 787 boundaries/metadata, Wikipedia text, Wikidata facts,
-- and predictions from the trained district models.

CREATE TABLE IF NOT EXISTS districts (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug                    TEXT NOT NULL UNIQUE,
    name                    TEXT NOT NULL,
    state                   TEXT,
    lat                     DOUBLE PRECISION,
    lon                     DOUBLE PRECISION,
    wikipedia_title           TEXT,
    wikipedia_url             TEXT,
    summary                  TEXT,
    body                     TEXT,
    facts                    JSONB NOT NULL DEFAULT '{}'::jsonb,
    landscape                TEXT,
    landscape_confidence     DOUBLE PRECISION,
    best_month               TEXT,
    best_month_confidence    DOUBLE PRECISION,
    crowd_level              TEXT,
    crowd_confidence         DOUBLE PRECISION,
    budget_band              TEXT,
    budget_confidence        DOUBLE PRECISION,
    similar_slugs            TEXT[] NOT NULL DEFAULT '{}',
    model_version            TEXT,
    fetched_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS districts_name_trgm_idx
    ON districts USING GIN (name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS districts_state_idx ON districts (state);
CREATE INDEX IF NOT EXISTS districts_landscape_idx ON districts (landscape);
CREATE INDEX IF NOT EXISTS districts_similar_gin_idx
    ON districts USING GIN (similar_slugs);