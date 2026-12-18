"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { getGuide } from "../../lib/api";
import type { GuideDetail } from "@p7/types";

const secondaryLink =
  "inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] border border-hairline bg-raised px-4 text-sm font-medium text-ink transition-colors hover:bg-surface";
const primaryLink =
  "inline-flex h-10 items-center justify-center rounded-[var(--radius-control)] bg-accent px-4 text-sm font-medium text-accent-contrast transition-opacity hover:opacity-90";

export default function GuidePage() {
  const params = useParams<{ slug: string }>();
  const slug = params?.slug;
  const [guide, setGuide] = useState<GuideDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) return;

    let cancelled = false;
    setLoading(true);
    setError(null);

    getGuide(slug)
      .then((data) => {
        if (!cancelled) setGuide(data);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load this guide. Check that the API is running.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [slug]);

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-24 text-secondary">
        Loading guide…
      </div>
    );
  }

  if (error || !guide) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-24">
        <h1 className="text-2xl font-medium text-ink">Guide not found</h1>
        <p className="mt-3 text-secondary">
          {error ?? "This guide may not exist or the API may be unavailable."}
        </p>
        <Link href="/guides" className={`${secondaryLink} mt-6`}>
          All guides
        </Link>
      </div>
    );
  }

  const destinationSlug = guide.destination?.slug;

  return (
    <article className="mx-auto max-w-3xl px-6 py-12">
      <Link href="/guides" className={secondaryLink}>
        All guides
      </Link>

      <p className="mt-8 font-mono text-xs tracking-wide text-muted">
        {guide.destination?.state ?? guide.destination?.kind ?? "Guide"}
      </p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">
        {guide.title}
      </h1>
      {guide.destination && (
        <p className="mt-2 text-secondary">
          {guide.destination.name}
          {guide.destination.state
            ? `, ${guide.destination.state}`
            : ""}
        </p>
      )}

      <div className="mt-8 whitespace-pre-line leading-relaxed text-secondary">
        {guide.body}
      </div>

      <div className="mt-8 flex flex-wrap gap-3">
        {destinationSlug && (
          <Link href={`/plan?destination=${destinationSlug}`} className={primaryLink}>
            Plan a trip
          </Link>
        )}
      </div>
    </article>
  );
}