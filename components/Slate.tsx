"use client";

import { useState, type ReactNode } from "react";

const choices = ["All", "Best bets", "Leans", "Passes", "Watchlist", "Changed"];

export function Slate({ cards }: { cards: { id: string; group: string; watch: boolean; changed: boolean; card: ReactNode }[] }) {
  const [active, setActive] = useState("All");
  const matches = (name: string) => cards.filter(c => name === "All" || c.group === name ||
    (name === "Watchlist" && c.watch) || (name === "Changed" && c.changed));
  const visible = matches(active);
  return <>
    <div className="filters" role="group" aria-label="Filter picks">
      {choices.map(name => <button key={name} aria-pressed={active === name} onClick={() => setActive(name)}>
        {name} · {matches(name).length}
      </button>)}
    </div>
    <p className="note">Watchlist includes changed inputs and picks waiting on a better number. Passes include coin flips in this view. All original plays stay in the record.</p>
    {!visible.length && <p className="empty">No games match this filter.</p>}
    {visible.map(c => <div key={c.id}>{c.card}</div>)}
  </>;
}
