"use client";

import Globe, { type GlobeMethods } from "react-globe.gl";
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";

type District = {
  id: number | string;
  slug: string;
  name: string;
  state: string | null;
  lat: number | null;
  lon: number | null;
  summary: string | null;
  facts: Record<string, unknown>;
  landscape: string | null;
  landscape_confidence: number | null;
  best_month: string | null;
  best_month_confidence: number | null;
  crowd_level: string | null;
  crowd_confidence: number | null;
  budget_band: string | null;
  budget_confidence: number | null;
  model_version: string | null;
  wikipedia_title: string | null;
  wikipedia_url: string | null;
};

type GeoFeature = {
  type: "Feature";
  properties: {
    name: string;
    state: string;
    district?: District | null;
    [key: string]: unknown;
  };
  geometry: { type: string; coordinates: unknown } | null;
};

type FeatureCollection = { type: "FeatureCollection"; features: GeoFeature[] };

type MetricKey = "landscape" | "best_month" | "crowd_level" | "budget_band";

const METRICS: { key: MetricKey; label: string }[] = [
  { key: "landscape", label: "Landscape" },
  { key: "best_month", label: "Best month" },
  { key: "crowd_level", label: "Crowd" },
  { key: "budget_band", label: "Budget" },
];

const METRIC_COLORS: Record<MetricKey, Record<string, string>> = {
  landscape: {
    hill: "#f59e0b",
    plain: "#22c55e",
    plateau: "#a16207",
    desert: "#d97706",
    coastal: "#06b6d4",
    island: "#a855f7",
  },
  best_month: {
    monsoon: "#2563eb",
    winter: "#7dd3fc",
    summer: "#f97316",
    "all year": "#22c55e",
  },
  crowd_level: {
    low: "#22c55e",
    moderate: "#f59e0b",
    high: "#ef4444",
  },
  budget_band: {
    low: "#22c55e",
    moderate: "#f59e0b",
    high: "#ef4444",
  },
};

const UNKNOWN_COLOR = "#64748b";
const INITIAL_VIEW = { lat: 22, lng: 79, altitude: 2.15 };

function numberFact(district: District, key: string): number | null {
  const value = district.facts?.[key];
  return typeof value === "number" ? value : null;
}

function formatNumber(value: number | null, maximumFractionDigits = 0): string {
  if (value === null) return "—";
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits,
  }).format(value);
}

function confidenceLabel(value: number | null): string {
  return value === null ? "no model" : `${Math.round(value * 100)}%`;
}

export function DistrictGlobe() {
  const [districts, setDistricts] = useState<District[]>([]);
  const [boundaries, setBoundaries] = useState<FeatureCollection>({
    type: "FeatureCollection",
    features: [],
  });
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [similar, setSimilar] = useState<District[]>([]);
  const [metric, setMetric] = useState<MetricKey>("landscape");
  const [stateFilter, setStateFilter] = useState("All");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const globeRef = useRef<GlobeMethods | undefined>(undefined);
  const containerRef = useRef<HTMLDivElement>(null);
  const sizeRef = useRef(size);
  sizeRef.current = size;

  useEffect(() => {
    if (loading) return;
    const element = containerRef.current;
    if (!element) return;
    const update = () =>
      setSize({
        width: element.clientWidth || window.innerWidth,
        height: element.clientHeight || window.innerHeight,
      });
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    const fallback = window.setInterval(() => {
      if (sizeRef.current.width === 0) update();
    }, 500);
    return () => {
      observer.disconnect();
      window.clearInterval(fallback);
    };
  }, [loading]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    Promise.all([
      fetch("/api/v1/districts?limit=1000").then(async (response) => {
        if (!response.ok) throw new Error(`District API ${response.status}`);
        return (await response.json()) as District[];
      }),
      fetch("/api/india-districts")
        .then(async (response) => {
          if (!response.ok) throw new Error(`Boundaries ${response.status}`);
          return (await response.json()) as FeatureCollection;
        })
        .catch(() => null),
    ])
      .then(([districtData, boundaryData]) => {
        if (cancelled) return;
        setDistricts(districtData);
        setBoundaries(boundaryData ?? { type: "FeatureCollection", features: [] });
      })
      .catch((cause: unknown) => {
        if (!cancelled) {
          setError(
            cause instanceof Error ? cause.message : "Could not load district data",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  useEffect(() => {
    if (!selectedSlug) {
      setSimilar([]);
      return;
    }
    let cancelled = false;
    fetch(`/api/v1/districts/${encodeURIComponent(selectedSlug)}/similar`)
      .then((response) => (response.ok ? (response.json() as Promise<District[]>) : []))
      .then((items) => {
        if (!cancelled) setSimilar(items);
      })
      .catch(() => {
        if (!cancelled) setSimilar([]);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedSlug]);

  useEffect(() => {
    if (!size.width) return;
    const timer = window.setTimeout(() => {
      globeRef.current?.pointOfView(INITIAL_VIEW, 0);
      const controls = globeRef.current?.controls?.();
      if (controls) {
        controls.autoRotate = true;
        controls.autoRotateSpeed = 0.35;
      }
    }, 250);
    return () => window.clearTimeout(timer);
  }, [size.width]);

  const features = useMemo(() => {
    const byKey = new Map(
      districts.map((district) => [`${district.state ?? ""}|${district.name}`, district]),
    );
    return boundaries.features.map((feature) => {
      const key = `${feature.properties.state}|${feature.properties.name}`;
      const district = byKey.get(key) ?? null;
      return {
        ...feature,
        properties: { ...feature.properties, district },
      };
    });
  }, [boundaries, districts]);

  const states = useMemo(() => {
    const values = new Set<string>();
    for (const district of districts) if (district.state) values.add(district.state);
    for (const feature of boundaries.features) {
      if (feature.properties.state) values.add(feature.properties.state);
    }
    return ["All", ...Array.from(values).sort()];
  }, [boundaries, districts]);

  const visibleDistricts = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return districts.filter((district) => {
      if (stateFilter !== "All" && district.state !== stateFilter) return false;
      if (!needle) return true;
      return (
        district.name.toLowerCase().includes(needle) ||
        (district.state ?? "").toLowerCase().includes(needle)
      );
    });
  }, [districts, query, stateFilter]);

  const visibleFeatures = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return features.filter((feature) => {
      if (stateFilter !== "All" && feature.properties.state !== stateFilter) {
        return false;
      }
      if (!needle) return true;
      return (
        feature.properties.name.toLowerCase().includes(needle) ||
        feature.properties.state.toLowerCase().includes(needle)
      );
    });
  }, [features, query, stateFilter]);

  const selected = districts.find((district) => district.slug === selectedSlug) ?? null;

  const colorFor = (district: District | null): string => {
    if (!district) return UNKNOWN_COLOR;
    const value = district[metric] as string | null;
    return METRIC_COLORS[metric][value ?? ""] ?? UNKNOWN_COLOR;
  };

  const points = useMemo(
    () =>
      visibleDistricts
        .filter((district) => district.lat !== null && district.lon !== null)
        .map((district) => ({ ...district, lat: district.lat as number, lon: district.lon as number })),
    [visibleDistricts],
  );

  const handlePointClick = (point: object) => {
    const slug = (point as { slug?: string }).slug;
    if (slug) setSelectedSlug(slug);
  };

  const handleSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const match =
      visibleDistricts.find((district) => district.name.toLowerCase() === query.trim().toLowerCase()) ??
      visibleDistricts.find((district) =>
        district.name.toLowerCase().includes(query.trim().toLowerCase()),
      );
    if (match) {
      setSelectedSlug(match.slug);
      globeRef.current?.pointOfView(
        { lat: match.lat ?? 22, lng: match.lon ?? 79, altitude: 1.5 },
        800,
      );
    }
  };

  const resetView = () => {
    globeRef.current?.pointOfView(INITIAL_VIEW, 900);
    setSelectedSlug(null);
    setQuery("");
    setStateFilter("All");
  };

  if (loading) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#05070a] text-sm text-slate-400">
        Loading India’s 787 districts…
      </div>
    );
  }

  if (error) {
    return (
      <div className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-[#05070a] px-6 text-center text-sm text-slate-300">
        <p>{error}</p>
        <button
          className="rounded-lg border border-white/15 px-4 py-2 text-white hover:bg-white/10"
          onClick={() => setReloadKey((key) => key + 1)}
        >
          Retry
        </button>
      </div>
    );
  }

  const withProfile = districts.filter((district) => district.model_version !== null).length;

  return (
    <div className="fixed inset-0 overflow-hidden bg-[#05070a] text-white">
      <div ref={containerRef} className="absolute inset-0" data-globe-size={`${size.width}x${size.height}`}>
        {size.width > 0 && size.height > 0 && (
          <Globe
            ref={globeRef}
            width={size.width}
            height={size.height}
            backgroundColor="#05070a"
            globeImageUrl="https://cdn.jsdelivr.net/npm/three-globe/example/img/earth-dark.jpg"
            showAtmosphere
            hexPolygonsData={visibleFeatures}
            hexPolygonResolution={() => 2}
            hexPolygonMargin={() => 0.055}
            hexPolygonColor={(feature: object) =>
              colorFor((feature as GeoFeature).properties.district ?? null)
            }
            hexPolygonLabel={(feature: object) => {
              const geo = feature as GeoFeature;
              const district = geo.properties.district;
              return (
                "<div style='font:12px/1.4 system-ui,sans-serif;color:#e2e8f0'>" +
                `<strong style='font-size:13px'>${geo.properties.name}</strong>` +
                `<div style='color:#94a3b8'>${geo.properties.state}</div>` +
                (district?.landscape
                  ? `<div style='margin-top:4px;color:#fcd34d'>${district.landscape}</div>`
                  : "") +
                "</div>"
              );
            }}
            pointsData={points}
            pointColor={(point: object) =>
              colorFor((point as District) ?? null)
            }
            pointRadius={() => 0.75}
            pointLabel={(point: object) => {
              const district = point as District;
              return (
                "<div style='font:12px/1.4 system-ui,sans-serif;color:#e2e8f0'>" +
                `<strong>${district.name}</strong>` +
                `<div style='color:#94a3b8'>${district.state ?? "India"}</div>` +
                "</div>"
              );
            }}
            onPointClick={handlePointClick}
            onGlobeClick={() => setSelectedSlug(null)}
          />
        )}
      </div>

      <aside className="absolute bottom-4 left-4 top-24 z-20 flex w-80 flex-col overflow-hidden rounded-2xl border border-white/10 bg-slate-950/70 p-4 backdrop-blur-md">
        <div className="flex items-center justify-between">
          <p className="text-xs uppercase tracking-[0.18em] text-slate-400">
            Districts
          </p>
          <span className="font-mono text-xs text-slate-500">
            {visibleDistricts.length}/{districts.length}
          </span>
        </div>
        <div className="mt-3 min-h-0 flex-1 overflow-y-auto pr-1">
          {visibleDistricts.length === 0 ? (
            <p className="text-sm text-slate-500">No districts match.</p>
          ) : (
            <ul className="space-y-0.5">
              {visibleDistricts.slice(0, 300).map((district) => (
                <li key={district.slug}>
                  <button
                    className={`flex w-full flex-col rounded-lg px-2 py-1.5 text-left hover:bg-white/10 ${
                      selectedSlug === district.slug ? "bg-white/10" : ""
                    }`}
                    onClick={() => setSelectedSlug(district.slug)}
                  >
                    <span className="text-sm font-medium">{district.name}</span>
                    <span className="text-xs text-slate-500">
                      {district.state ?? "India"}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="mt-3 border-t border-white/10 pt-3 text-[11px] leading-relaxed text-slate-500">
          <p>
            Model {selected?.model_version ?? "20261218T051949Z"} · pilot
            keyword labels
          </p>
          <p className="mt-1">
            Boundaries: best-effort depiction · © OpenStreetMap contributors
          </p>
        </div>
      </aside>

      <div className="pointer-events-none absolute inset-0 z-10 bg-[radial-gradient(circle_at_50%_45%,transparent_45%,rgba(2,6,23,0.72)_100%)]" />

      <header className="absolute left-4 right-4 top-4 z-20 flex flex-wrap items-start justify-between gap-3">
        <div className="max-w-md rounded-2xl border border-white/10 bg-slate-950/70 p-4 backdrop-blur-md">
          <p className="text-xs uppercase tracking-[0.22em] text-cyan-300">P7 · India</p>
          <h1 className="mt-1 text-2xl font-semibold">Every district, in 3D</h1>
          <p className="mt-1 text-sm text-slate-400">
            {boundaries.features.length} district boundaries · {districts.length} profiles ·{" "}
            {withProfile} model-predicted
          </p>
        </div>

        <div className="pointer-events-auto flex flex-col items-end gap-2 rounded-2xl border border-white/10 bg-slate-950/70 p-3 backdrop-blur-md sm:items-end">
          <div className="flex flex-wrap items-center gap-2">
            <label className="text-xs text-slate-400" htmlFor="metric">
              Metric
            </label>
            <select
              id="metric"
              className="rounded-lg border border-white/15 bg-slate-900 px-2 py-1 text-sm text-white"
              value={metric}
              onChange={(event) => setMetric(event.target.value as MetricKey)}
            >
              {METRICS.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label}
                </option>
              ))}
            </select>

            <label className="text-xs text-slate-400" htmlFor="state">
              State
            </label>
            <select
              id="state"
              className="max-w-[14rem] rounded-lg border border-white/15 bg-slate-900 px-2 py-1 text-sm text-white"
              value={stateFilter}
              onChange={(event) => setStateFilter(event.target.value)}
            >
              {states.map((state) => (
                <option key={state} value={state}>
                  {state}
                </option>
              ))}
            </select>

            <form onSubmit={handleSearch} className="flex items-center gap-1">
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search district…"
                className="w-40 rounded-lg border border-white/15 bg-slate-900 px-2 py-1 text-sm text-white placeholder:text-slate-500"
              />
              <button className="rounded-lg bg-cyan-500 px-2 py-1 text-sm font-medium text-slate-950">
                Go
              </button>
            </form>

            <button
              className="rounded-lg border border-white/15 px-2 py-1 text-sm text-slate-300 hover:bg-white/10"
              onClick={resetView}
            >
              Reset
            </button>
          </div>
          <p className="text-xs text-slate-500">Drag to rotate · scroll to zoom · click a district</p>
        </div>
      </header>

      <div className="absolute bottom-4 left-4 z-20 rounded-2xl border border-white/10 bg-slate-950/70 p-3 backdrop-blur-md">
        <p className="mb-2 text-xs uppercase tracking-[0.18em] text-slate-400">Legend</p>
        <div className="flex flex-wrap gap-2">
          {Object.entries(METRIC_COLORS[metric]).map(([label, color]) => (
            <span key={label} className="flex items-center gap-1 text-xs text-slate-300">
              <span
                className="inline-block h-2.5 w-2.5 rounded-sm"
                style={{ backgroundColor: color }}
              />
              {label}
            </span>
          ))}
          <span className="flex items-center gap-1 text-xs text-slate-400">
            <span
              className="inline-block h-2.5 w-2.5 rounded-sm"
              style={{ backgroundColor: UNKNOWN_COLOR }}
            />
            no profile
          </span>
        </div>
      </div>

      {selected && (
        <aside className="absolute bottom-4 left-4 right-4 z-20 max-h-[60vh] overflow-y-auto rounded-2xl border border-white/10 bg-slate-950/90 p-5 shadow-2xl backdrop-blur-md sm:bottom-4 sm:left-auto sm:right-4 sm:top-20 sm:h-[calc(100vh-9rem)] sm:w-[22rem]">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-[0.18em] text-cyan-300">{selected.state ?? "India"}</p>
              <h2 className="mt-1 text-2xl font-semibold">{selected.name}</h2>
            </div>
            <button
              className="rounded-lg border border-white/15 px-2 py-1 text-slate-300 hover:bg-white/10"
              onClick={() => setSelectedSlug(null)}
              aria-label="Close district panel"
            >
              ×
            </button>
          </div>

          <p className="mt-3 text-sm leading-relaxed text-slate-300">
            {selected.summary?.slice(0, 700) || "No profile text available yet."}
          </p>

          <div className="mt-4 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl border border-white/10 bg-white/5 p-2">
              <p className="text-[10px] uppercase tracking-wide text-slate-500">Population</p>
              <p className="mt-1 text-sm font-medium">
                {formatNumber(numberFact(selected, "population"))}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-2">
              <p className="text-[10px] uppercase tracking-wide text-slate-500">Area (km²)</p>
              <p className="mt-1 text-sm font-medium">
                {formatNumber(numberFact(selected, "area_km2"), 1)}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-2">
              <p className="text-[10px] uppercase tracking-wide text-slate-500">Density</p>
              <p className="mt-1 text-sm font-medium">
                {formatNumber(numberFact(selected, "density_per_km2"))}
              </p>
            </div>
          </div>

          <div className="mt-4 space-y-3">
            <p className="text-xs uppercase tracking-[0.18em] text-slate-400">Model predictions</p>
            {[
              ["Landscape", selected.landscape, selected.landscape_confidence],
              ["Best month", selected.best_month, selected.best_month_confidence],
              ["Crowd", selected.crowd_level, selected.crowd_confidence],
              ["Budget", selected.budget_band, selected.budget_confidence],
            ].map(([label, value, confidence]) => (
              <div key={label as string}>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-slate-400">{label as string}</span>
                  <span className="font-medium">
                    {(value as string | null) ?? "not predicted"}{" "}
                    <span className="text-xs text-slate-500">
                      ({confidenceLabel(confidence as number | null)})
                    </span>
                  </span>
                </div>
                <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-cyan-400"
                    style={{
                      width: `${Math.max(4, Math.min(100, ((confidence as number | null) ?? 0) * 100))}%`,
                    }}
                  />
                </div>
              </div>
            ))}
            {selected.model_version && (
              <p className="text-[11px] text-slate-500">
                Model {selected.model_version}
              </p>
            )}
          </div>

          {similar.length > 0 && (
            <div className="mt-4 border-t border-white/10 pt-4">
              <p className="text-xs uppercase tracking-[0.18em] text-slate-400">Similar districts</p>
              <ul className="mt-2 space-y-1">
                {similar.map((item) => (
                  <li key={item.slug}>
                    <button
                      className="flex w-full flex-col rounded-lg px-2 py-1.5 text-left hover:bg-white/10"
                      onClick={() => setSelectedSlug(item.slug)}
                    >
                      <span className="text-sm font-medium">{item.name}</span>
                      <span className="text-xs text-slate-500">{item.state ?? "India"}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {(selected.wikipedia_url || selected.wikipedia_title) && (
            <a
              className="mt-4 inline-flex rounded-lg border border-white/15 px-3 py-2 text-sm text-cyan-300 hover:bg-white/10"
              href={
                selected.wikipedia_url ??
                `https://en.wikipedia.org/wiki/${encodeURIComponent(
                  (selected.wikipedia_title ?? "").replace(/ /g, "_"),
                )}`
              }
              target="_blank"
              rel="noreferrer"
            >
              Read the Wikipedia article
            </a>
          )}
        </aside>
      )}
    </div>
  );
}