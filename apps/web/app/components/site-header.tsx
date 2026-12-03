import Link from "next/link";

const links = [
  { href: "/explore", label: "Explore" },
  { href: "/plan", label: "Plan" },
  { href: "/budget", label: "Budget" },
  { href: "/guides", label: "Guides" },
];

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-20 border-b border-hairline bg-canvas/85 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Link
          href="/"
          className="flex items-center gap-2 text-[17px] font-medium tracking-tight text-ink"
        >
          <span aria-hidden className="inline-block h-2.5 w-2.5 rounded-[3px] bg-accent" />
          P7
        </Link>
        <nav aria-label="Primary" className="flex items-center gap-1">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-[var(--radius-control)] px-3 py-2 text-sm text-secondary transition-colors duration-150 hover:bg-raised hover:text-ink"
            >
              {link.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
