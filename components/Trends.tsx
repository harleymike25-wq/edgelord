"use client";

import { useState } from "react";
import type { Game, WeeklyPoint } from "@/lib/types";
import { signed, units } from "@/lib/format";

type Point = { label: string; value: number };

function Trend({ points, label, profit = false }: { points: Point[]; label: string; profit?: boolean }) {
  const [index, select] = useState<number | null>(null);
  const i = Math.min(index ?? points.length - 1, points.length - 1);
  const values = points.map(p => p.value);
  const low = Math.min(...values, 0);
  const high = Math.max(...values, 0);
  const x = (j: number) => 8 + 584 * j / Math.max(1, points.length - 1);
  const y = (v: number) => 116 - 104 * (v - low) / (high - low || 1);
  const show = profit ? units : signed;
  return (
    <figure className="trend">
      <figcaption>{label} <strong>{points[i].label} · {show(points[i].value)}</strong></figcaption>
      <svg viewBox="0 0 600 128" role="img" aria-label={label}
        onPointerMove={e => {
          const b = e.currentTarget.getBoundingClientRect();
          select(Math.max(0, Math.round(((e.clientX - b.left) * 600 / b.width - 8) / 584 * (points.length - 1))));
        }}>
        <path d={`M8 ${y(0)} H592`} stroke="var(--line-strong)" strokeDasharray="4 4" />
        <polyline fill="none" stroke="var(--accent)" strokeWidth="2.5"
          points={points.map((p, j) => `${x(j)},${y(p.value)}`).join(" ")} />
        {points.map((p, j) => <circle key={j} cx={x(j)} cy={y(p.value)}
          r={i === j ? 6 : 3} fill={i === j ? "var(--text)" : "var(--accent)"} />)}
      </svg>
      {points.length > 1 && <input type="range" aria-label={label} aria-valuetext={points[i].label + " " + show(points[i].value)}
        min={0} max={points.length - 1} value={i} onChange={e => select(+e.target.value)} />}
      <div><span>{points[0].label} · {show(points[0].value)}</span><span>{points.at(-1)!.label} · {show(points.at(-1)!.value)}</span></div>
    </figure>
  );
}

export function ProfitTrend({ weekly }: { weekly: WeeklyPoint[] }) {
  let sum = 0;
  const points = weekly.map(w => ({ label: "Week " + w.week, value: sum += w.units }));
  return points.length ? <Trend label="Cumulative units · all picks" points={points} profit /> : null;
}

export function LineHistory({ game }: { game: Game }) {
  const p = game.prediction;
  if (!p || p.pick_type !== "spread") return null;
  const sign = p.pick_side === game.home_team ? -1 : 1;
  const points = (game.line_history ?? []).map(row => ({
    label: new Date(row.at).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" }) + " ET",
    value: sign * row.line,
  }));
  return <>
    {points.length > 0 && <Trend label={p.pick_side + " spread · observed changes"} points={points} />}
    <p className="note">{p.pick_side} · First observed {points.length ? signed(points[0].value) : "unavailable"}
      {" · "}At pick {p.line_at_pick == null ? "unavailable" : signed(-p.line_at_pick)}
      {" · "}{game.final ? "Close" : "Latest"} {game.closing_spread_home == null ? "unavailable" : signed(sign * game.closing_spread_home)}</p>
  </>;
}
