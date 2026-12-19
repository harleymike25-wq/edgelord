import Link from "next/link";

import type { SeasonPayload } from "@/lib/types";

function Logo() {
  return (
    <Link href="/" className="logo" aria-label="Edgelord, rebis — home">
      <span className="logo-mark" aria-hidden="true"><span /></span>
      <h1 className="logo-word">EDGELORD</h1>
      <span className="logo-tag">rebis</span>
    </Link>
  );
}

const pages = [
  { key: "picks", href: "/", label: "Picks" },
  { key: "consensus", href: "/consensus", label: "Consensus" },
  { key: "record", href: "/record", label: "Record" },
  { key: "ratings", href: "/ratings", label: "Ratings" },
  { key: "lab", href: "/lab", label: "Lab" },
] as const;

export function Masthead({
  payload,
  active = "picks",
}: {
  payload?: SeasonPayload;
  active?: (typeof pages)[number]["key"];
}) {
  return (
    <>
      <header className="masthead">
        <div className="brand-panel">
          <div className="brand-arches" aria-hidden="true"><span /><span /><span /></div>
          <Logo />
        </div>
        <nav className="masthead-nav" aria-label="Main navigation">
          {pages.map(({ key, href, label }) => (
            <Link key={key} href={href} aria-current={key === active ? "page" : undefined}>
              {label}
            </Link>
          ))}
        </nav>
      </header>
      {payload && (
        <p className="generated">
          {payload.season} season · updated{" "}
          {new Date(payload.generated_at).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}
        </p>
      )}
    </>
  );
}

/**
 * The dev snapshot contains placeholder paragraphs, not model output. Saying so
 * loudly is the whole point -- a fabricated write-up that reads like a real
 * prediction is worse than no dashboard at all.
 */
export function SyntheticBanner({ payload }: { payload: SeasonPayload }) {
  if (!payload.synthetic) return null;
  return (
    <div className="banner">
      <strong>Placeholder data.</strong> These picks and paragraphs are synthetic
      output from <code>scripts/seed_dev_snapshot.py</code>, generated so the layout
      could be built before any real predictions existed. Nothing here is a read on
      a game. Run <code>edgelord predict</code> then <code>edgelord sync</code> to
      replace it.
    </div>
  );
}

export function WeekNav({
  weeks,
  current,
  season,
}: {
  weeks: number[];
  current: number;
  season: number;
}) {
  if (weeks.length < 2) return null;
  return (
    <nav className="tabs" aria-label="Weeks">
      {weeks.map((w) => (
        <Link key={w} href={`/week/${w}?season=${season}`} aria-current={w === current ? "page" : undefined}>
          Wk {w}
        </Link>
      ))}
    </nav>
  );
}
