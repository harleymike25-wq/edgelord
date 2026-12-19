"use client";

import Link from "next/link";
import { useState } from "react";
import { aiVsStats, duelRecord, type SolReview } from "@/lib/solComparison";
import type { Consensus, ConsensusMarket, Decision, ForecastName, Game } from "@/lib/types";

const models = ["Edgelord", "Sol", "Ridge", "Efficiency", "Blend"] as const;
const roles = {
  Edgelord: "AI analyst", Sol: "Independent AI", Ridge: "Score model",
  Efficiency: "Advanced stats", Blend: "Market blend",
};
const markets = { spread: "Spread", winner: "Winner", totals: "Total" } as const;
const groups = ["All", "Unanimous", "Split", "2–2", "AI split", "Against all stats", "On line", "Incomplete"] as const;
const duel = "AI vs Statistics";
type BoardFilter = Filter | typeof duel;
type Filter = typeof groups[number];

function matches(d: Decision, filter: Filter) {
  if (filter === "AI split") return !!d.votes.Sol && d.votes.Edgelord === -d.votes.Sol;
  if (filter === "2–2") {
    const votes = [d.votes.Edgelord, d.votes.Sol, d.votes.Ridge, d.votes.Efficiency];
    return votes.filter(v => v === 1).length === 2 && votes.filter(v => v === -1).length === 2;
  }
  if (filter === "Against all stats") {
    const live = d.votes.Edgelord;
    return !!live && d.votes.Ridge === -live && d.votes.Efficiency === -live && d.votes.Blend === -live;
  }
  return filter === "All" || filter === d.group;
}
type Row = { id: string; home: string; away: string; week: number; panel: Consensus; final: Game["final"]; sol: SolReview | null; reviewSide: string | null; reviewedMarket?: string };

function SolCell({ row, market }: { row: Row; market: ConsensusMarket }) {
  const sol = row.sol;
  const reviewed = sol?.market === market ? sol : null;
  const status = reviewed ? reviewed.overruled ? "Overruled" : reviewed.agrees ? "Agrees" : "Disagrees"
    : market === "winner" ? "No winner call" : sol ? "Other market" : "No review";
  return <div className="vote-cell sol-cell" data-side={reviewed?.sameLine ? reviewed.side : undefined}>
    <span className="vote-mobile">Sol · {roles.Sol}</span>
    <strong>{reviewed ? sideName(row, market, reviewed.side) : "—"}</strong>
    <small>{reviewed ? "Legacy review" : status}
      {reviewed?.confidence != null && <span title="Sol’s confidence score"> · {reviewed.confidence}</span>}
    </small>
  </div>;
}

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
      if (name === "Sol" && d.votes.Sol == null) return <SolCell key={name} row={row} market={market} />;
      const v = d.votes[name];
      return <div key={name} className="vote-cell" data-side={v}>
        <span className="vote-mobile">{name} · {roles[name]}</span>
        <strong>{v == null ? "—" : sideName(row, market, v)}</strong>
        <small>{placement(row, market, name)}</small>
        {name === "Sol" && row.reviewSide && (market === "spread" ? "spread" : market === "totals" ? "total" : "") === row.reviewedMarket &&
          <small>Review · {row.reviewSide}</small>}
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

export function ConsensusBoard({ rows, initialWeek, showDuel }: { rows: Row[]; initialWeek: number; showDuel: boolean }) {
  const weeks = [...new Set(rows.map(r => r.week))].sort((a, b) => b - a);
  const [week, setWeek] = useState(weeks.includes(initialWeek) ? initialWeek : weeks[0]);
  const [market, setMarket] = useState<ConsensusMarket>("spread");
  const [filter, setFilter] = useState<BoardFilter>(showDuel ? duel : "All");
  const [widest, setWidest] = useState(false);
  const slate = rows.filter(r => r.week === week);
  const duels = slate.filter(r => aiVsStats(r.panel, market));
  const record = duelRecord(rows, market);
  const visible = filter === duel ? duels : slate.filter(r => matches(r.panel[market], filter));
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
      "Each cell shows over or under and the projected combined score."} Sol forecasts first. Its later review is shown separately and never votes.</p>
    <div className="filters" role="group" aria-label="Agreement">
      <button className="duel-filter" aria-pressed={filter === duel} onClick={() => setFilter(filter === duel ? "All" : duel)}>
        {duel} · {duels.length}
      </button>
      {groups.map(g => <button key={g} aria-pressed={filter === g} onClick={() => setFilter(g)}>
        {g} · {slate.filter(r => matches(r.panel[market], g)).length}
      </button>)}
      <button className="range-sort" aria-pressed={widest} onClick={() => setWidest(!widest)}>Widest range first</button>
    </div>
    <div className="duel-summary">
      <div><strong>AI vs Statistics</strong><p>Edgelord and independent Sol agree. All three statistical models take the other side at the same line.</p></div>
      <div aria-live="polite"><strong>Season wins · AI {record.ai} · Stats {record.stats}</strong>
        <p>{record.pending} pending · {record.pushes} pushes</p></div>
    </div>
    <div className="vote-head"><span>Matchup</span>{models.map(n => <span key={n}>{n}<small>{roles[n]}</small></span>)}<span>Consensus<small>Majority</small></span></div>
    {visible.map(r => <ComparisonRow key={r.id} row={r} market={market} />)}
    {!visible.length && <p className="empty">No games match this filter.</p>}
    {market !== "winner" && slate.some(r => r.panel.moved) &&
      <p className="note">* Captured lines differed. Every model is compared with the same displayed number.</p>}
    <details>
      <summary>How to read agreement</summary>
      <p className="note">Edgelord analyzes the matchup. Sol projects scores independently before reading Edgelord’s pick. Ridge learns from past scores. Efficiency uses play-by-play statistics. Blend averages Ridge and the market.</p>
      <p className="note">Three of Edgelord, Sol, Ridge and Efficiency decide the call. A 2–2 split has no call. Without Sol v1 the original three voters need two votes. Blend shares Ridge’s input and has no deciding vote. Against all stats shows Edgelord opposing all three statistical forecasts, regardless of Sol’s review.</p>
      <p className="note">Unanimous means all available forecasts project the same side. Split means at least one model is on each side. On line means a model abstains at the exact number and the others do not disagree. Incomplete games have no consensus call. The range is the difference between the highest and lowest projection.</p>
      <p className="note">The reference is the saved Edgelord line, then Ridge’s or Efficiency’s if unavailable. Blend keeps its original projection. Edgelord uses the standing score projection, which can differ from an overruled pick. These calls are tracked separately from the official record.</p>
    </details>
    <Results rows={rows} market={market} />
  </section>;
}
