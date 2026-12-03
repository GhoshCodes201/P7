-- OSM identity for destinations so place nodes can be merged with curated rows.

ALTER TABLE destinations ADD COLUMN IF NOT EXISTS osm_type TEXT;
ALTER TABLE destinations ADD COLUMN IF NOT EXISTS osm_id BIGINT;

CREATE UNIQUE INDEX IF NOT EXISTS destinations_osm_identity_idx
    ON destinations (osm_type, osm_id)
    WHERE osm_type IS NOT NULL AND osm_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS destinations_kind_idx ON destinations (kind);
