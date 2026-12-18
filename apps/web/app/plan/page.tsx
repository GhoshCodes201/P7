"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { getDestinations } from "../lib/api";
import type { Destination } from "@p7/types";

type Pace = "relaxed" | "balanced" | "active";
type Interest =
  | "monuments"
  | "food"
  | "nature"
  | "markets"
  | "museums";

interface PlanItem {
  time: string;
  text: string;
}

interface PlanDay {
  day: number;
  items: PlanItem[];
  note: string;
}

const INTERESTS = [
  { id: "monuments", label: "Monuments & heritage" },
  { id: "food", label: "Food" },
  { id: "nature", label: "Nature" },
  { id: "markets", label: "Markets" },
  { id: "museums", label: "Museums" },
] as const;

const ACTIVITY_POOL: Record<Interest, string[]> = {
  monuments: [
    "Visit a UNESCO monument early in the morning",
    "Explore a fort or palace complex",
    "Walk a heritage street with a local guide",
  ],
  food: [
    "Take a guided food walk",
    "Eat at a bustling local market",
    "Join a cooking class or tasting",
  ],
  nature: [
    "Take a nature walk or garden stroll",
    "Visit a viewpoint at sunset",
    "Spend a slow hour by a river or lake",
  ],
  markets: [
    "Browse a local market for textiles and crafts",
    "Visit a workshop or artisan lane",
    "Compare prices and pick up a small souvenir",
  ],
  museums: [
    "Visit a museum or art gallery",
    "Explore a heritage site with interpretive displays",
    "Spend time in a cultural centre",
  ],
};

const TIPS = [
  "Cluster activities by area to reduce travel.",
  "Start major sites early to beat crowds.",
  "Keep one unscheduled block for rest or discoveries.",
  "Check opening hours and transport before you go.",
  "Leave room for a long lunch.",
];

const SLOTS: Record<Pace, string[]> = {
  relaxed: ["Morning"],
  balanced: ["Morning", "Afternoon"],
  active: ["Morning", "Afternoon", "Evening"],
};

const PACE_LABELS: Record<Pace, string> = {
  relaxed: "Relaxed",
  balanced: "Balanced",
  active: "Active",
};

const inputClass =
  "mt-2 h-11 w-full rounded-[var(--radius-control)] border border-hairline bg-surface px-4 text-sm text-ink outline-none transition-colors placeholder:text-muted focus:border-accent";

function seededRandom(seed: number): () => number {
  let value = Math.abs(seed) || 1;
  return () => {
    value = (value * 1664525 + 1013904223) % 4294967296;
    return value / 4294967296;
  };
}

function shuffle<T>(items: T[], random: () => number): T[] {
  const copy = [...items];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(random() * (index + 1));
    const current = copy[index];
    const swap = copy[swapIndex];
    if (current === undefined || swap === undefined) continue;
    copy[index] = swap;
    copy[swapIndex] = current;
  }
  return copy;
}

function buildItinerary(
  destination: string,
  days: number,
  pace: Pace,
  interests: Interest[],
  seed: number,
): PlanDay[] {
  const pool = interests.flatMap((interest) => ACTIVITY_POOL[interest]);
  if (pool.length === 0) return [];

  const slots = SLOTS[pace];

  return Array.from({ length: days }, (_, dayIndex) => {
    const random = seededRandom(seed + dayIndex * 97 + 13);
    const activities = shuffle(pool, random);
    const items: PlanItem[] = slots.map((time, slotIndex) => ({
      time,
      text:
        activities[slotIndex % activities.length] ??
        "Explore at your own pace.",
    }));

    return {
      day: dayIndex + 1,
      items,
      note:
        TIPS[(dayIndex + seed) % TIPS.length] ??
        "Check opening hours and transport before you go.",
    };
  });
}

export default function PlanPage() {
  const [destinations, setDestinations] = useState<Destination[]>([]);
  const [destinationSlug, setDestinationSlug] = useState("");
  const [days, setDays] = useState(3);
  const [pace, setPace] = useState<Pace>("balanced");
  const [interests, setInterests] = useState<Interest[]>(["monuments", "food"]);
  const [version, setVersion] = useState(0);
  const [copyState, setCopyState] = useState("Copy");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    getDestinations(100)
      .then((data) => {
        if (cancelled) return;
        setDestinations(data);
        const requested = new URLSearchParams(
          window.location.search,
        ).get("destination");
        setDestinationSlug((current) => {
          if (current && data.some((destination) => destination.slug === current)) {
            return current;
          }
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

  const selectedDestination =
    destinations.find((destination) => destination.slug === destinationSlug) ??
    destinations[0];

  const itinerary = useMemo(
    () =>
      buildItinerary(
        selectedDestination?.name ?? "India",
        days,
        pace,
        interests,
        version,
      ),
    [selectedDestination?.name, days, pace, interests, version],
  );

  const toggleInterest = (interest: Interest) => {
    setInterests((current) =>
      current.includes(interest)
        ? current.filter((item) => item !== interest)
        : [...current, interest],
    );
  };

  const copyItinerary = async () => {
    const text = itinerary
      .map(
        (day) =>
          `Day ${day.day}\n${day.items
            .map((item) => `${item.time}: ${item.text}`)
            .join("\n")}`,
      )
      .join("\n\n");

    try {
      await navigator.clipboard.writeText(text);
      setCopyState("Copied");
    } catch {
      setCopyState("Copy failed");
    }
    window.setTimeout(() => setCopyState("Copy"), 2000);
  };

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <p className="font-mono text-xs tracking-wide text-muted">
        PHASE 3 · PLANNER
      </p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">
        Smart trip planner
      </h1>
      <p className="mt-3 max-w-2xl leading-relaxed text-secondary">
        Choose a destination, days, pace, and interests. P7 builds a day-by-day
        draft you can adjust or copy.
      </p>

      {error && (
        <p className="mt-6 rounded-[var(--radius-card)] border border-hairline bg-surface p-4 text-sm text-secondary">
          {error}
        </p>
      )}

      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <section className="rounded-[var(--radius-card)] border border-hairline bg-surface p-6">
          <h2 className="text-lg font-medium text-ink">Plan details</h2>

          <div className="mt-5 space-y-4">
            <div>
              <label htmlFor="plan-destination" className="text-sm font-medium text-ink">
                Destination
              </label>
              <select
                id="plan-destination"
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
                <label htmlFor="plan-days" className="text-sm font-medium text-ink">
                  Days
                </label>
                <input
                  id="plan-days"
                  type="number"
                  min={1}
                  max={14}
                  value={days}
                  onChange={(event) =>
                    setDays(Math.max(1, Math.min(14, Number(event.target.value) || 1)))
                  }
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="plan-pace" className="text-sm font-medium text-ink">
                  Pace
                </label>
                <select
                  id="plan-pace"
                  value={pace}
                  onChange={(event) => setPace(event.target.value as Pace)}
                  className={inputClass}
                >
                  {(Object.keys(PACE_LABELS) as Pace[]).map((option) => (
                    <option key={option} value={option}>
                      {PACE_LABELS[option]}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <span className="text-sm font-medium text-ink">Interests</span>
              <div className="mt-2 space-y-2">
                {INTERESTS.map((interest) => (
                  <label
                    key={interest.id}
                    className="flex items-center gap-3 text-sm text-secondary"
                  >
                    <input
                      type="checkbox"
                      checked={interests.includes(interest.id)}
                      onChange={() => toggleInterest(interest.id)}
                      className="h-4 w-4 accent-[var(--p7-accent)]"
                    />
                    {interest.label}
                  </label>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => setVersion((current) => current + 1)}
              className="inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] border border-hairline bg-raised px-4 text-sm font-medium text-ink transition-colors hover:bg-surface"
            >
              Regenerate
            </button>
            <button
              type="button"
              onClick={copyItinerary}
              className="inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] bg-accent px-4 text-sm font-medium text-accent-contrast transition-opacity hover:opacity-90"
            >
              {copyState} itinerary
            </button>
          </div>
        </section>

        <section className="min-w-0">
          {selectedDestination && (
            <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
              <div>
                <h2 className="text-xl font-medium text-ink">
                  {selectedDestination.name}
                </h2>
                <p className="mt-1 text-sm text-secondary">
                  {selectedDestination.state ?? selectedDestination.kind} ·{" "}
                  {days} {days === 1 ? "day" : "days"} · {PACE_LABELS[pace].toLowerCase()}
                </p>
              </div>
              <Link
                href={`/budget?destination=${selectedDestination.slug}`}
                className="text-sm font-medium text-accent underline-offset-2 hover:underline"
              >
                Adjust budget
              </Link>
            </div>
          )}

          {interests.length === 0 ? (
            <div className="rounded-[var(--radius-card)] border border-hairline bg-surface p-6 text-secondary">
              Choose at least one interest to build an itinerary.
            </div>
          ) : itinerary.length === 0 ? (
            <div className="rounded-[var(--radius-card)] border border-hairline bg-surface p-6 text-secondary">
              No activities are available for these interests yet.
            </div>
          ) : (
            <div className="space-y-4">
              {itinerary.map((day) => (
                <article
                  key={day.day}
                  className="rounded-[var(--radius-card)] border border-hairline bg-surface p-5"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h3 className="font-medium text-ink">Day {day.day}</h3>
                    <p className="text-xs text-muted">{day.note}</p>
                  </div>
                  <div className="mt-4 space-y-3">
                    {day.items.map((item) => (
                      <div
                        key={item.time}
                        className="grid grid-cols-[92px_1fr] gap-3 text-sm"
                      >
                        <span className="font-mono text-xs text-muted">
                          {item.time}
                        </span>
                        <span className="text-secondary">{item.text}</span>
                      </div>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          )}

          <p className="mt-4 text-xs leading-relaxed text-muted">
            Draft itinerary only. Verify opening hours, transport, and prices
            before booking; this is not a reservation.
          </p>
        </section>
      </div>
    </div>
  );
}