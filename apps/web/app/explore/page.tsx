"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { IndiaMap, type MapPoint } from "../components/india-map";
import { getDestinations, searchPlaces } from "../lib/api";
import type { Destination } from "@p7/types";

interface ExploreItem {
  id: string;
  title: string;
  subtitle: string;
  description?: string;
  lat: number | null;
  lon: number | null;
  href?: string;
  kind: string;
}

const primaryLink =
  "inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] bg-accent px-4 text-sm font-medium text-accent-contrast transition-opacity hover:opacity-90";
const secondaryLink =
  "inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] border border-hairline bg-raised px-4 text-sm font-medium text-ink transition-colors hover:bg-surface";

export default function ExplorePage() {
  const [destinations, setDestinations] = useState<Destination[]>([]);
  const [items, setItems] = useState<ExploreItem[]>([]);
  const [query, setQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("All");
  const [selected, setSelected] = useState<ExploreItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);
  const requestId = useRef(0);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);

    getDestinations(100)
      .then((data) => {
        if (!cancelled) setDestinations(data);
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load destinations. Check that the API is running.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const baseItems = useMemo<ExploreItem[]>(
    () =>
      destinations.map((destination) => ({
        id: destination.slug,
        title: destination.name,
        subtitle: destination.state ?? destination.kind,
        description: destination.summary ?? undefined,
        lat: destination.lat,
        lon: destination.lon,
        href: `/guides/${destination.slug}`,
        kind: destination.kind,
      })),
    [destinations],
  );

  const states = useMemo(() => {
    const values = destinations
      .map((destination) => destination.state)
      .filter((state): state is string => Boolean(state));
    return ["All", ...Array.from(new Set(values)).sort()];
  }, [destinations]);

  useEffect(() => {
    const filteredBase = baseItems.filter(
      (item) => stateFilter === "All" || item.subtitle === stateFilter,
    );

    if (query.trim().length < 2) {
      setItems(filteredBase);
      setSearching(false);
      return;
    }

    const id = ++requestId.current;
    setSearching(true);

    const timer = setTimeout(() => {
      searchPlaces(query.trim(), 20)
        .then((response) => {
          if (id !== requestId.current) return;
          const hits = response.hits
            .filter((hit) => hit.lat !== null && hit.lon !== null)
            .map((hit) => ({
              id: hit.id,
              title: hit.title,
              subtitle: hit.subtitle ?? hit.kind,
              description:
                hit.source === "destination" ? undefined : `Found by ${hit.source}`,
              lat: hit.lat,
              lon: hit.lon,
              href: hit.url ?? undefined,
              kind: hit.kind,
            }));
          setItems(hits);
        })
        .catch(() => {
          if (id === requestId.current) setItems(filteredBase);
        })
        .finally(() => {
          if (id === requestId.current) setSearching(false);
        });
    }, 300);

    return () => clearTimeout(timer);
  }, [query, baseItems, stateFilter]);

  const mapPoints = useMemo(
    () =>
      items.flatMap((item) =>
        item.lat !== null && item.lon !== null
          ? [
              {
                id: item.id,
                lat: item.lat,
                lon: item.lon,
                title: item.title,
                subtitle: item.subtitle,
              },
            ]
          : [],
      ),
    [items],
  );

  const handleSelect = useCallback(
    (point: MapPoint) => {
      setSelected(items.find((item) => item.id === point.id) ?? null);
    },
    [items],
  );

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-6 py-24 text-secondary">
        Loading destinations…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <p className="font-mono text-xs tracking-wide text-muted">
        PHASE 2 · EXPLORE
      </p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">
        Explore India
      </h1>
      <p className="mt-3 max-w-2xl leading-relaxed text-secondary">
        Browse destinations by state or search for a place. Points come from the
        destinations index, with search results from the place index when it has
        been populated.
      </p>

      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(320px,0.7fr)]">
        <div className="h-[520px] overflow-hidden rounded-[var(--radius-card)] border border-hairline bg-surface">
          <IndiaMap
            points={mapPoints}
            selectedId={selected?.id ?? null}
            onSelect={handleSelect}
          />
        </div>

        <aside className="flex flex-col gap-4">
          <div>
            <label
              htmlFor="place-search"
              className="text-sm font-medium text-ink"
            >
              Search places
            </label>
            <input
              id="place-search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Try Delhi, Rajasthan, or a town"
              className="mt-2 h-11 w-full rounded-[var(--radius-control)] border border-hairline bg-surface px-4 text-sm text-ink outline-none transition-colors placeholder:text-muted focus:border-accent"
            />
            {searching && (
              <p className="mt-2 text-xs text-muted">Searching…</p>
            )}
          </div>

          <div>
            <label
              htmlFor="state-filter"
              className="text-sm font-medium text-ink"
            >
              State
            </label>
            <select
              id="state-filter"
              value={stateFilter}
              onChange={(event) => setStateFilter(event.target.value)}
              className="mt-2 h-11 w-full rounded-[var(--radius-control)] border border-hairline bg-surface px-4 text-sm text-ink outline-none transition-colors focus:border-accent"
            >
              {states.map((state) => (
                <option key={state} value={state}>
                  {state}
                </option>
              ))}
            </select>
          </div>

          <div className="max-h-[360px] space-y-2 overflow-y-auto pr-1">
            {items.length === 0 && (
              <p className="rounded-[var(--radius-card)] border border-hairline bg-surface p-4 text-sm text-secondary">
                No mapped places found. Try a destination name.
              </p>
            )}
            {items.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelected(item)}
                className={`w-full rounded-[var(--radius-card)] border p-4 text-left transition-colors ${
                  selected?.id === item.id
                    ? "border-accent bg-surface"
                    : "border-hairline bg-surface/60 hover:bg-surface"
                }`}
              >
                <span className="block text-sm font-medium text-ink">
                  {item.title}
                </span>
                <span className="mt-1 block text-xs text-secondary">
                  {item.subtitle}
                </span>
                {item.description && (
                  <span className="mt-2 block text-xs leading-relaxed text-muted">
                    {item.description}
                  </span>
                )}
              </button>
            ))}
          </div>
        </aside>
      </div>

      {selected && (
        <section className="mt-8 rounded-[var(--radius-card)] border border-hairline bg-surface p-6">
          <p className="font-mono text-xs tracking-wide text-muted">
            {selected.kind}
          </p>
          <h2 className="mt-2 text-2xl font-medium tracking-[-0.02em] text-ink">
            {selected.title}
          </h2>
          <p className="mt-1 text-sm text-secondary">{selected.subtitle}</p>
          {selected.description && (
            <p className="mt-4 max-w-3xl leading-relaxed text-secondary">
              {selected.description}
            </p>
          )}
          <div className="mt-6 flex flex-wrap gap-3">
            {selected.href && (
              <Link href={selected.href} className={secondaryLink}>
                Open guide
              </Link>
            )}
            {selected.href?.startsWith("/guides/") && (
              <Link
                href={`/plan?destination=${selected.href.slice("/guides/".length)}`}
                className={primaryLink}
              >
                Plan a trip
              </Link>
            )}
          </div>
        </section>
      )}

      {error && (
        <p className="mt-6 rounded-[var(--radius-card)] border border-hairline bg-surface p-4 text-sm text-secondary">
          {error}
        </p>
      )}
    </div>
  );
}