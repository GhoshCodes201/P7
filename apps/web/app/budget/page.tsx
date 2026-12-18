"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { getDestinations } from "../lib/api";
import type { Destination } from "@p7/types";

type Style = "budget" | "mid" | "comfort";
type Currency = "INR" | "EUR" | "USD";

interface CostModel {
  stay: [number, number];
  food: [number, number];
  transport: [number, number];
  activities: [number, number];
}

const MODELS: Record<Style, CostModel> = {
  budget: {
    stay: [400, 800],
    food: [300, 600],
    transport: [150, 300],
    activities: [200, 500],
  },
  mid: {
    stay: [1200, 2500],
    food: [700, 1200],
    transport: [300, 600],
    activities: [500, 1200],
  },
  comfort: {
    stay: [3000, 6000],
    food: [1200, 2000],
    transport: [600, 1200],
    activities: [1000, 2500],
  },
};

const CATEGORIES = [
  { key: "stay", label: "Stay" },
  { key: "food", label: "Food" },
  { key: "transport", label: "Local transport" },
  { key: "activities", label: "Activities" },
] as const;

const STYLE_LABELS: Record<Style, string> = {
  budget: "Budget",
  mid: "Mid-range",
  comfort: "Comfort",
};

const FALLBACK_RATES: Record<Currency, number> = {
  INR: 1,
  EUR: 0.0109,
  USD: 0.0119,
};

const inputClass =
  "mt-2 h-11 w-full rounded-[var(--radius-control)] border border-hairline bg-surface px-4 text-sm text-ink outline-none transition-colors placeholder:text-muted focus:border-accent";

export default function BudgetPage() {
  const [destinations, setDestinations] = useState<Destination[]>([]);
  const [destinationSlug, setDestinationSlug] = useState("");
  const [days, setDays] = useState(5);
  const [travelers, setTravelers] = useState(2);
  const [style, setStyle] = useState<Style>("mid");
  const [currency, setCurrency] = useState<Currency>("INR");
  const [rates, setRates] = useState(FALLBACK_RATES);
  const [liveRates, setLiveRates] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    getDestinations(100)
      .then((data) => {
        if (cancelled) return;
        setDestinations(data);
        setDestinationSlug((current) => {
          if (current && data.some((destination) => destination.slug === current)) {
            return current;
          }
          const requested = new URLSearchParams(
            window.location.search,
          ).get("destination");
          if (requested && data.some((destination) => destination.slug === requested)) {
            return requested;
          }
          return data[0]?.slug ?? "";
        });
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load destinations. Check that the API is running.");
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;

    fetch("https://api.frankfurter.app/latest?from=INR&to=EUR,USD")
      .then((response) => response.json())
      .then((data: { rates?: Partial<Record<Currency, number>> }) => {
        if (cancelled) return;
        const eur = data.rates?.EUR;
        const usd = data.rates?.USD;
        if (!eur || !usd) return;
        setRates({ INR: 1, EUR: eur, USD: usd });
        setLiveRates(true);
      })
      .catch(() => {
        // Keep the built-in fallback rates when the rate service is unavailable.
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const selectedDestination =
    destinations.find((destination) => destination.slug === destinationSlug) ??
    destinations[0];

  const units = Math.max(1, days) * Math.max(1, travelers);

  const totals = useMemo(() => {
    const model = MODELS[style];
    const low = CATEGORIES.reduce(
      (sum, category) => sum + model[category.key][0],
      0,
    ) * units;
    const high = CATEGORIES.reduce(
      (sum, category) => sum + model[category.key][1],
      0,
    ) * units;
    return { low, high };
  }, [style, units]);

  const format = (valueInr: number) =>
    new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(valueInr * rates[currency]);

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <p className="font-mono text-xs tracking-wide text-muted">
        PHASE 3 · BUDGET
      </p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">
        Travel budget
      </h1>
      <p className="mt-3 max-w-2xl leading-relaxed text-secondary">
        Build a transparent planning range for stay, food, transport, and
        activities. Adjust the trip details and see the total update.
      </p>

      {error && (
        <p className="mt-6 rounded-[var(--radius-card)] border border-hairline bg-surface p-4 text-sm text-secondary">
          {error}
        </p>
      )}

      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <section className="rounded-[var(--radius-card)] border border-hairline bg-surface p-6">
          <h2 className="text-lg font-medium text-ink">Trip details</h2>

          <div className="mt-5 space-y-4">
            <div>
              <label htmlFor="budget-destination" className="text-sm font-medium text-ink">
                Destination
              </label>
              <select
                id="budget-destination"
                value={selectedDestination?.slug ?? ""}
                onChange={(event) => setDestinationSlug(event.target.value)}
                className={inputClass}
              >
                {destinations.length === 0 && <option value="">No destinations</option>}
                {destinations.map((destination) => (
                  <option key={destination.slug} value={destination.slug}>
                    {destination.name}
                    {destination.state ? `, ${destination.state}` : ""}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label htmlFor="budget-days" className="text-sm font-medium text-ink">
                  Days
                </label>
                <input
                  id="budget-days"
                  type="number"
                  min={1}
                  max={60}
                  value={days}
                  onChange={(event) =>
                    setDays(Math.max(1, Number(event.target.value) || 1))
                  }
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="budget-travelers" className="text-sm font-medium text-ink">
                  Travelers
                </label>
                <input
                  id="budget-travelers"
                  type="number"
                  min={1}
                  max={20}
                  value={travelers}
                  onChange={(event) =>
                    setTravelers(Math.max(1, Number(event.target.value) || 1))
                  }
                  className={inputClass}
                />
              </div>
            </div>

            <div>
              <label htmlFor="budget-style" className="text-sm font-medium text-ink">
                Style
              </label>
              <select
                id="budget-style"
                value={style}
                onChange={(event) => setStyle(event.target.value as Style)}
                className={inputClass}
              >
                {(Object.keys(STYLE_LABELS) as Style[]).map((option) => (
                  <option key={option} value={option}>
                    {STYLE_LABELS[option]}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="budget-currency" className="text-sm font-medium text-ink">
                Currency
              </label>
              <select
                id="budget-currency"
                value={currency}
                onChange={(event) => setCurrency(event.target.value as Currency)}
                className={inputClass}
              >
                <option value="INR">INR — Indian rupee</option>
                <option value="EUR">EUR — euro</option>
                <option value="USD">USD — US dollar</option>
              </select>
            </div>
          </div>

          <p className="mt-5 text-xs leading-relaxed text-muted">
            Estimates exclude international flights and are per person per day.
            Prices, season, and destination choice can move these ranges
            substantially.
          </p>
        </section>

        <section className="rounded-[var(--radius-card)] border border-hairline bg-surface p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-medium text-ink">Cost estimate</h2>
              <p className="mt-1 text-sm text-secondary">
                {selectedDestination
                  ? `${selectedDestination.name}${selectedDestination.state ? `, ${selectedDestination.state}` : ""} · ${days} days · ${travelers} traveler${travelers === 1 ? "" : "s"}`
                  : "Load destinations to see an estimate"}
              </p>
            </div>
            <span className="rounded-[var(--radius-control)] bg-raised px-3 py-1 text-xs text-secondary">
              {liveRates ? "Live rates" : "Fallback rates"}
            </span>
          </div>

          <div className="mt-6 overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-muted">
                  <th className="py-2 font-medium">Category</th>
                  <th className="py-2 text-right font-medium">Per person/day</th>
                  <th className="py-2 text-right font-medium">Trip</th>
                </tr>
              </thead>
              <tbody>
                {CATEGORIES.map((category) => {
                  const [low, high] = MODELS[style][category.key];
                  return (
                    <tr key={category.key} className="border-t border-hairline">
                      <td className="py-3 text-ink">{category.label}</td>
                      <td className="py-3 text-right text-secondary">
                        {format(low)} – {format(high)}
                      </td>
                      <td className="py-3 text-right text-secondary">
                        {format(low * units)} – {format(high * units)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot>
                <tr className="border-t border-hairline">
                  <td className="py-4 font-medium text-ink">Total</td>
                  <td className="py-4" />
                  <td className="py-4 text-right font-medium text-ink">
                    {format(totals.low)} – {format(totals.high)}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <p className="max-w-md text-xs leading-relaxed text-muted">
              Planning ranges only. Verify opening hours, transport, and prices
              before booking.{" "}
              {currency === "INR"
                ? "No conversion applied."
                : "Converted using the selected currency's rate."}
            </p>
            {selectedDestination && (
              <Link
                href={`/plan?destination=${selectedDestination.slug}`}
                className="inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] bg-accent px-4 text-sm font-medium text-accent-contrast transition-opacity hover:opacity-90"
              >
                Plan this trip
              </Link>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}