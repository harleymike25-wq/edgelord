"use client";

import Link from "next/link";
import { useState } from "react";
import type { Consensus, ConsensusMarket, Decision, ForecastName, Game } from "@/lib/types";

const models: ForecastName[] = ["Edgelord", "Ridge", "Efficiency", "Blend"];
const markets = { spread: "Spread", winner: "Winner", totals: "Total" } as const;
const groups = ["All", "Unanimous", "Split", "2–2", "Edgelord alone", "On line", "Incomplete"] as const;
type Filter = typeof groups[number];

function matches(d: Decision, filter: Filter) {
  if (filter === "2–2") {
    const votes = Object.values(d.votes);
    return votes.filter(v => v === 1).length === 2 && votes.filter(v => v === -1).length === 2;
  }
  if (filter === "Edgelord alone") {
    const live = d.votes.Edgelord;
    return !!live && models.slice(1).every(name => d.votes[name] === -live);
  }
  return filter === "All" || filter === d.group;
}
type Row = { id: string; home: string; away: string; week: number; panel: Consensus; final: Game["final"] };

function sideName(row: Row, market: ConsensusMarket, vote: number) {
  if (!vote) return market === "winner" ? "Even" : "On line";
  if (market === "totals") return vote > 0 ? "Over" : "Under";
  return vote > 0 ? row.home : row.away;
}

function reference({ panel, home, away }: Row, market: ConsensusMarket) {
  if (market === "winner") return "Straight up";
  if (market === "totals") return "Total " + panel.total;
  return panel.line === 0 ? "Pick’em" : (panel.line > 0 ? home : away) + " −" + Math.abs(panel.line);
}

function placement(row: Row, market: ConsensusMarket, name: ForecastName) {
  const forecast = row.panel.forecasts[name];
  if (!forecast) return "Missing";
  const [margin, total] = forecast;
  if (market === "totals") return total.toFixed(1) + " pts";
  if (!margin) return "Even";
  return (margin > 0 ? row.home : row.away) + " by " + Math.abs(margin).toFixed(1);
}

function voteSplit(row: Row, market: ConsensusMarket) {
  const { votes } = row.panel[market];
  const counts = [1, -1, 0].map(side => Object.values(votes).filter(v => v === side).length);
  return counts.map((n, i) => n ? n + " " + sideName(row, market, [1, -1, 0][i]) : null)
    .filter(Boolean).join(" · ");
}

function ComparisonRow({ row, market }: { row: Row; market: ConsensusMarket }) {
  const d = row.panel[market];
  return <article className="vote-row" id={row.id} style={{ scrollMarginTop: "4rem" }}>
    <div className="vote-game">
      <Link href={`/game/${row.id}`}>{row.away} at {row.home} ↗</Link>
      <small>{reference(row, market)}{row.panel.moved && market !== "winner" ? " *" : ""}</small>
      {row.final && <small>Final {row.final.away}–{row.final.home}</small>}
    </div>
    {models.map(name => {
      const v = d.votes[name];
      return <div key={name} className="vote-cell" data-side={v}>
        <span className="vote-mobile">{name}</span>
        <strong>{v == null ? "—" : sideName(row, market, v)}</strong>
        <small>{placement(row, market, name)}</small>
      </div>;
    })}
    <div className="vote-result">
      <strong>{d.side ? sideName(row, market, d.side) : "No call"}</strong>
      {d.outcome && <span className={d.outcome === "win" ? "pos" : d.outcome === "loss" ? "neg" : ""}> · {d.outcome}</span>}
      <small>{d.group} · {d.span.toFixed(1)} pt range</small>
      <small>{voteSplit(row, market)}</small>
    </div>
  </article>;
}

function Results({ rows, market }: { rows: Row[]; market: ConsensusMarket }) {
  const finals = rows.filter(r => r.panel[market].outcome);
  return <>
    <h3 className="section">Season results · {markets[market]}</h3>
    {!finals.length ? <p className="note">Waiting for the first graded consensus call.</p> :
      <table><thead><tr><th>Agreement</th><th>Calls</th><th>W–L–{market === "winner" ? "T" : "P"}</th><th>Win rate</th></tr></thead>
        <tbody>{groups.slice(1, -1).map(group => {
          const sample = finals.filter(r => matches(r.panel[market], group));
          const wins = sample.filter(r => r.panel[market].outcome === "win").length;
          const losses = sample.filter(r => r.panel[market].outcome === "loss").length;
          return <tr key={group}><td>{group}</td><td>{sample.length}</td>
            <td>{wins}–{losses}–{sample.length - wins - losses}</td>
            <td>{wins + losses ? (100 * wins / (wins + losses)).toFixed(1) + "%" : "—"}</td></tr>;
        })}</tbody>
      </table>}
  </>;
}

export function ConsensusBoard({ rows, initialWeek }: { rows: Row[]; initialWeek: number }) {
  const weeks = [...new Set(rows.map(r => r.week))].sort((a, b) => b - a);
  const [week, setWeek] = useState(weeks.includes(initialWeek) ? initialWeek : weeks[0]);
  const [market, setMarket] = useState<ConsensusMarket>("spread");
  const [filter, setFilter] = useState<Filter>("All");
  const [widest, setWidest] = useState(false);
  const slate = rows.filter(r => r.week === week);
  const visible = slate.filter(r => matches(r.panel[market], filter));
  if (widest) visible.sort((a, b) => b.panel[market].span - a.panel[market].span);
  return <section className="consensus">
    <div className="slate-heading">
      <h2>Model consensus</h2>
      <select aria-label="Week" value={week} onChange={e => { setWeek(+e.target.value); setFilter("All"); }}>
        {weeks.map(w => <option value={w} key={w}>Week {w}</option>)}
      </select>
    </div>
    <div className="filters markets" role="group" aria-label="Comparison">
      {(Object.keys(markets) as ConsensusMarket[]).map(k => <button key={k} aria-pressed={market === k}
        onClick={() => { setMarket(k); setFilter("All"); }}>{markets[k]}</button>)}
    </div>
    <p className="note">{market === "spread" ? "Each cell shows the projected cover side above the predicted winner and margin." :
      market === "winner" ? "Each cell shows the predicted winner and margin, independent of the spread." :
      "Each cell shows over or under and the projected combined score."} Two of Edgelord, Ridge and Efficiency decide the call. Blend shares Ridge’s input and has no extra vote.</p>
    <div className="filters" role="group" aria-label="Agreement">
      {groups.map(g => <button key={g} aria-pressed={filter === g} onClick={() => setFilter(g)}>
        {g} · {slate.filter(r => matches(r.panel[market], g)).length}
      </button>)}
      <button className="range-sort" aria-pressed={widest} onClick={() => setWidest(!widest)}>Widest range first</button>
    </div>
    <p className="note">The 2–2 and Edgelord alone filters show subsets of split games.</p>
    <div className="vote-head"><span>Matchup</span>{models.map(n => <span key={n}>{n}</span>)}<span>Consensus</span></div>
    {visible.map(r => <ComparisonRow key={r.id} row={r} market={market} />)}
    {!visible.length && <p className="empty">No games match this filter.</p>}
    {market !== "winner" && slate.some(r => r.panel.moved) &&
      <p className="note">* Captured lines differed. Every model is compared with the same displayed number.</p>}
    <details>
      <summary>How to read agreement</summary>
      <p className="note">Unanimous means all four project the same side. Split means at least one model is on each side. On line means a model abstains at the exact number and the others do not disagree. Incomplete games have no consensus call. The range is the difference between the highest and lowest projection.</p>
      <p className="note">The reference is the saved Edgelord line, then Ridge’s or Efficiency’s if unavailable. Blend keeps its original projection. Edgelord uses the standing score projection, which can differ from an overruled pick. These calls are tracked separately from the official record.</p>
    </details>
    <Results rows={rows} market={market} />
  </section>;
}
