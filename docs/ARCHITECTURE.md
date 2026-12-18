# P7 Architecture — districts, model, and 3D map

## 1. Data layer

**Boundaries.** 787 district features come from `vardhan-maps` (OSM-derived,
best-effort Government-of-India-aligned depiction). They are committed as
`apps/web/app/data/india_districts.json` (1.7 MB FeatureCollection) and served
by `/api/india-districts`. This is a visualization depiction, not survey-grade
or official boundary data. The data is ODbL 1.0; the vardhan-maps code is MIT.
Attribution: “© OpenStreetMap contributors” plus the vardhan-maps notice.

**District metadata.** `data/india_districts.json` contains 787 rows with
`name`, `state`, `lat`, and `lon` (centroids from the same boundary data). It
is the ingest manifest and the merge key source.

**Profiles.** `services/ingest/ingest/districts.py` resolves each district to a
Wikipedia article (exact title, then search, with the `Sharavasti → Shravasti`
alias), stores the intro/full plaintext, and pulls population/area/density from
Wikidata via the page's Wikidata QID. Rows are upserted by slug. The current
database has 787/787 profiles, 714 with Wikidata facts, and 787 with predictions.

Schema: `db/migrations/004_districts.sql` (table `districts`), mirrored by the
`District` ORM model and `DistrictOut`/`DistrictDetail` schemas.

## 2. Ingest pipeline

```bash
cd services/ingest
.venv/bin/python -m ingest.districts \
  --metadata /path/to/india_districts.json --skip-existing
.venv/bin/python -m ingest.train_districts
```

- `--skip-existing` avoids re-resolving rows that already have a body.
- The script uses an identifying User-Agent, retries 429/5xx/timeouts, and
  writes an `ingest_runs` row.
- Missing/failed titles are reported in the run stats; the Sharavasti alias is
  the only manual correction needed for the current 787-row manifest.
- The ingest does not touch prediction columns; retraining refreshes them.

## 3. Prediction model

`train_districts.py` builds a TF-IDF matrix (1–2 gram n-grams, min_df 2, 30k
features) from each district's Wikipedia text and trains a random forest per
target:

- `landscape` (hill/plain/plateau/desert/coastal/island)
- `best_month` (monsoon/winter/summer/all year)
- `crowd_level` (low/moderate/high)
- `budget_band` (low/moderate/high)

Labels come from transparent keyword rules in the text, not human review. The
script holds out 20% per target, reports accuracy/macro-F1, predicts all rows,
and updates `landscape`, `best_month`, `crowd_level`, `budget_band`, their
confidences, `similar_slugs` (TF-IDF cosine kNN), and `model_version`. If a
target has fewer than 30 labels it uses a distance-weighted kNN instead; the
current 787-row run has enough labels for random forests on all four targets.

Current metrics (`data/models/district_model_metrics.json`, model version
`20261218T051949Z`):

| Target | Labeled | Accuracy | Macro F1 |
| --- | ---: | ---: | ---: |
| Landscape | 526 | 0.6415 | 0.5114 |
| Best month | 121 | 0.7200 | 0.3073 |
| Crowd | 68 | 0.7143 | 0.4061 |
| Budget | 67 | 0.6429 | 0.4123 |

These are pilot numbers on noisy keyword labels. The model is not a production
accuracy claim. To improve it: reviewed labels, more sources, embeddings/a
stronger text model, and per-target calibration. The joblib artifact is in
`data/models/` locally and is git-ignored; retrain to regenerate it.

## 4. API

- `GET /api/v1/districts?limit=&offset=&q=&state=&landscape=`
- `GET /api/v1/districts/{slug}` (includes similar)
- `GET /api/v1/districts/{slug}/similar?limit=`
- `GET /api/india-districts` (web route; the 787-feature GeoJSON)

The web server rewrites `/api/v1/:path*` to `API_URL` (default
`http://localhost:8000`) via `apps/web/next.config.mjs`. Tests live in
`apps/api/tests/test_districts.py`; the full suite is 13 passing.

## 5. 3D globe

`apps/web/app/components/district-globe.tsx` renders `react-globe.gl` with:

- 787 hex polygons colored by the selected metric, plus points at centroids;
- metric/state/search controls, reset, and a district panel (facts, predictions
  with confidence, similar districts, Wikipedia link);
- a lazy client-only wrapper (`globe-client.tsx` with `ssr: false`) because
  three/WebGL cannot render during SSR; the page is a static shell that loads
  the globe client-side;
- the boundary GeoJSON is a static server route/import, and the district API
  supplies profiles/predictions.

The globe was verified in headless Chromium: canvas 780×437, 787/787 profiles
and model-predicted counts, and a search for “Delhi” selecting Central Delhi
with its predictions, similar districts, and Wikipedia link.

## 6. Verification

- API: 13 tests pass (`pytest` in `apps/api`).
- Web: `npm run build` passes; `/explore` returns 200 and renders the canvas.
- Data: 787 district rows, 787 bodies, 787 predictions/similar, 714 facts.
- Browser: globe canvas mounted; search/selection panel works.

## 7. Limitations and attribution

- Wikipedia/Wikidata is the current corpus; no OSM travel-site/routing corpus yet.
- The labels are rule-derived; the model is a pilot, not a production recommender.
- Boundaries are not official/survey-grade; disputed segments are best-effort.
- The geocoding profile (Photon/Nominatim) remains optional/off by default.
- Attribution: OSM contributors (ODbL), Wikipedia contributors (CC BY-SA),
  Wikidata (CC0), vardhan-maps (MIT code/ODbL data), three/react-globe.gl
  (MIT). Keep the credits in the UI/docs when redistributing.