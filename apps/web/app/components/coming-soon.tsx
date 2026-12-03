import Link from "next/link";

interface ComingSoonProps {
  phase: string;
  title: string;
  description: string;
}

export function ComingSoon({ phase, title, description }: ComingSoonProps) {
  return (
    <div className="mx-auto max-w-3xl px-6 py-24">
      <p className="font-mono text-xs tracking-wide text-muted">{phase}</p>
      <h1 className="mt-3 text-3xl font-medium tracking-[-0.02em] text-ink md:text-4xl">{title}</h1>
      <p className="mt-4 max-w-xl leading-relaxed text-secondary">{description}</p>
      <Link
        href="/"
        className="mt-8 inline-flex h-11 items-center rounded-[var(--radius-control)] border border-hairline bg-raised px-5 text-sm font-medium text-ink transition-colors duration-150 hover:bg-surface"
      >
        Back to the map
      </Link>
    </div>
  );
}
