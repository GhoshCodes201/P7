"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { getGuides } from "../lib/api";
import type { GuideDetail } from "@p7/types";

export default function GuidesPage() {
  const [guides, setGuides] = useState<GuideDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);

    getGuides(50)
      .then((data) => {
        if (!cancelled) setGuides(data);
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load guides. Check that the API is running.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <p className="font-mono text-xs tracking-wide text-muted">
        PHASE 2 · GUIDES
      </p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">
        Destination guides
      </h1>
      <p className="mt-3 max-w-2xl leading-relaxed text-secondary">
        Practical, source-backed notes on what to see and how to plan. Every guide
        is tied to a destination in the P7 index.
      </p>

      {loading && <p className="mt-10 text-secondary">Loading guides…</p>}
      {error && (
        <p className="mt-10 rounded-[var(--radius-card)] border border-hairline bg-surface p-4 text-secondary">
          {error}
        </p>
      )}
      {!loading && !error && guides.length === 0 && (
        <p className="mt-10 text-secondary">
          No guides are published yet. Explore destinations in the meantime.
        </p>
      )}

      {!loading && !error && guides.length > 0 && (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {guides.map((guide) => (
            <Link
              key={guide.slug}
              href={`/guides/${guide.slug}`}
              className="group flex flex-col rounded-[var(--radius-card)] border border-hairline bg-surface p-5 transition-colors hover:bg-raised"
            >
              <p className="font-mono text-xs tracking-wide text-muted">
                {guide.destination?.state ?? guide.destination?.kind ?? "Guide"}
              </p>
              <h2 className="mt-2 text-lg font-medium text-ink group-hover:underline">
                {guide.title}
              </h2>
              <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-secondary">
                {guide.body}
              </p>
              <p className="mt-auto pt-4 text-xs text-muted">
                {guide.published_at
                  ? new Date(guide.published_at).toLocaleDateString()
                  : "Undated"}
              </p>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}