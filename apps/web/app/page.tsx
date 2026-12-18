import Link from "next/link";

import { HomeMap } from "./components/home-map";

const primaryLink =
  "inline-flex h-12 items-center justify-center rounded-[var(--radius-control)] bg-accent px-6 text-base font-medium text-accent-contrast transition-opacity duration-150 hover:opacity-90";
const secondaryLink =
  "inline-flex h-12 items-center justify-center rounded-[var(--radius-control)] border border-hairline bg-raised px-6 text-base font-medium text-ink transition-colors duration-150 hover:bg-surface";

const kpis = [
  { value: "787", label: "districts", note: "full India coverage" },
  { value: "787", label: "profiles", note: "Wikipedia + Wikidata" },
  { value: "714", label: "fact-backed", note: "population/area/density" },
  { value: "pilot", label: "model", note: "4 predictions per district" },
];

const features = [
  {
    title: "Explore India",
    body: "Browse by state, region, or theme, and search any place — including small towns most maps skip.",
  },
  {
    title: "Smart trip planner",
    body: "Give dates, budget, interests, and pace. Get a day-by-day itinerary that respects travel time and opening hours.",
  },
  {
    title: "Travel budget",
    body: "See stay, food, transport, and activity costs as transparent ranges, with live currency conversion.",
  },
  {
    title: "Destination guides",
    body: "What to see, when to go, how to reach it, and local tips — every claim backed by a source.",
  },
  {
    title: "Interactive map",
    body: "A full-screen 3D district globe with filters, search, and a panel for facts, predictions, and similar places.",
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-7xl px-6 pb-16">
      <section className="grid gap-10 py-12 lg:grid-cols-[1.05fr_1fr] lg:items-center md:py-20">
        <div>
          <p className="font-mono text-xs tracking-wide text-muted">
            INDIA, MAPPED END TO END
          </p>
          <h1 className="mt-3 max-w-xl text-balance text-4xl font-medium leading-[1.06] tracking-[-0.03em] text-ink md:text-6xl">
            Plan India down to the smallest town.
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-relaxed text-secondary">
            Explore every district, build a realistic itinerary, price the trip,
            and navigate with a live map — all in one place.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/explore" className={primaryLink}>
              Explore the map
            </Link>
            <Link href="/plan" className={secondaryLink}>
              Start planning
            </Link>
          </div>

          <dl className="mt-8 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-hairline bg-hairline sm:grid-cols-4">
            {kpis.map((kpi) => (
              <div key={kpi.label} className="bg-surface p-4">
                <dt className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                  {kpi.label}
                </dt>
                <dd className="mt-1 text-2xl font-medium text-ink">
                  {kpi.value}
                </dd>
                <dd className="mt-1 text-xs text-secondary">{kpi.note}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="h-[420px] overflow-hidden rounded-2xl border border-hairline bg-surface md:h-[520px]">
          <HomeMap />
        </div>
      </section>

      <section aria-labelledby="features-heading" className="pb-4">
        <h2 id="features-heading" className="text-sm font-medium text-muted">
          What P7 does
        </h2>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((feature) => (
            <li
              key={feature.title}
              className="rounded-[var(--radius-card)] border border-hairline bg-surface p-5"
            >
              <h3 className="text-[15px] font-medium text-ink">
                {feature.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-secondary">
                {feature.body}
              </p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
