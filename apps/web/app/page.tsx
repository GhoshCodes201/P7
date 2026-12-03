import Link from "next/link";

import { IndiaMap } from "./components/india-map";

const primaryLink =
  "inline-flex h-12 items-center justify-center rounded-[var(--radius-control)] bg-accent px-6 text-base font-medium text-accent-contrast transition-opacity duration-150 hover:opacity-90";
const secondaryLink =
  "inline-flex h-12 items-center justify-center rounded-[var(--radius-control)] border border-hairline bg-raised px-6 text-base font-medium text-ink transition-colors duration-150 hover:bg-surface";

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
    body: "Clustered points of interest, live GPS, routing, and offline-ready tiles for the road.",
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-6">
      <section className="grid gap-10 py-16 md:grid-cols-[1.05fr_1fr] md:items-center md:py-24">
        <div>
          <p className="font-mono text-xs tracking-wide text-muted">INDIA, MAPPED END TO END</p>
          <h1 className="mt-3 max-w-xl text-balance text-4xl font-medium leading-[1.06] tracking-[-0.03em] text-ink md:text-6xl">
            Plan India down to the smallest town.
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-relaxed text-secondary">
            Explore destinations, build a realistic itinerary, price the trip, and navigate with a
            live map and GPS — all in one place.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/plan" className={primaryLink}>
              Start planning
            </Link>
            <Link href="/explore" className={secondaryLink}>
              Explore the map
            </Link>
          </div>
        </div>

        <div className="h-[360px] overflow-hidden rounded-[var(--radius-card)] border border-hairline bg-surface shadow-[0_8px_24px_rgba(0,0,0,0.06)] md:h-[440px]">
          <IndiaMap />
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
              <h3 className="text-[15px] font-medium text-ink">{feature.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-secondary">{feature.body}</p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
