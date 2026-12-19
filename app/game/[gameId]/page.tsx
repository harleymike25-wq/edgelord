import { LineHistory } from "@/components/Trends";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Masthead, SyntheticBanner } from "@/components/Chrome";
import { DecisionTable, FactorPanel } from "@/components/Factors";
import { ConvictionTag, PickBadge, RecheckBanner, TimingTag } from "@/components/GameCard";
import { HeadToHeadTable, MatchupTables } from "@/components/MatchupTable";
import { PostMortemPanel } from "@/components/PostMortem";
import { SolPanel, SolStages } from "@/components/Sol";
import {
  clv,
  edgeOn,
  finalScore,
  isCoinFlip,
  kickoff,
  projectedResult,
  signed,
  titleCase,
  totalLean,
  units,
} from "@/lib/format";
import { findGame, loadSeason } from "@/lib/data";

export const dynamic = "force-dynamic";

export default async function GamePage({
  params,
}: {
  params: Promise<{ gameId: string }>;
}) {
  const { gameId } = await params;
  const payload = await loadSeason(Number(gameId.split("_")[0]));
  if (!payload) notFound();

  const game = findGame(payload.games, gameId);
  if (!game) notFound();

  const p = game.prediction;
  const r = game.result;
  const score = finalScore(game);
  const ou = totalLean(game, p);

  return (
    <>
      <Masthead payload={payload} />
      <Link
        href={`/week/${game.week}?season=${game.season}`}
        className="back"
      >
        ← Week {game.week}
      </Link>
      <SyntheticBanner payload={payload} />

      <div className="detail">
        <h2>
          {game.away_team} at {game.home_team}
        </h2>
        <p className="generated">
          {kickoff(game)} · {game.stadium}
          {game.roof ? ` · ${game.roof}` : ""}
        </p>

        <p>
          <ConvictionTag conviction={p?.conviction} />
          <PickBadge game={game} />
        </p>

        {game.consensus && (
          <p className="note">
            <Link href={`/consensus?season=${game.season}&week=${game.week}#${game.game_id}`}>
              Compare models · Spread {game.consensus.spread.group.toLowerCase()} · Winner {game.consensus.winner.group.toLowerCase()} · Total {game.consensus.totals.group.toLowerCase()} →
            </Link>
          </p>
        )}
        {p ? (
          <>
            <RecheckBanner game={game} />
            <TimingTag game={game} withReason />
            {p.headline && <p className="headline">{p.headline}</p>}

            {/* Rendered as separate paragraphs. One unbroken block with figures
                buried mid-sentence is exactly what this replaces. */}
            <div className="analysis">
              {p.paragraph.split(/\n\s*\n/).map((para, i) => (
                <p key={i}>{para.trim()}</p>
              ))}
            </div>

            {game.sol_v1 && <SolStages game={game} />}
            {game.review && (game.sol_v1
              ? <details><summary>Earlier reviewer-only verdict</summary><SolPanel review={game.review} /></details>
              : <SolPanel review={game.review} />)}

            {game.post_mortem && <PostMortemPanel pm={game.post_mortem} />}

            <LineHistory game={game} />
            <dl className="kv">
              <dt>Predictor</dt>
              <dd>{p.version ?? p.model}</dd>
              <dt>Prior hit rate</dt>
              <dd>{p.calibrated ? <>{p.calibrated.pct}% · 95% interval {p.calibrated.low}–{p.calibrated.high}% · {p.calibrated.n} similar picks</> : "Too few comparable results"}</dd>

              <dt>Edge</dt>
              <dd>
                {edgeOn(p)}
                {isCoinFlip(p.edge) && (
                  <span className="source"> · coin flip: the line is about right by its own number</span>
                )}
              </dd>

              <dt>Projected</dt>
              <dd>
                {projectedResult(game, p)} · total{" "}
                {p.projected_total.toFixed(1)}
              </dd>

              {ou && (
                <>
                  <dt>Over/under</dt>
                  <dd>
                    {ou.side
                      ? `${titleCase(ou.side)} ${ou.line}: projects ${ou.projected.toFixed(1)}, ${ou.edge.toFixed(1)} ${ou.side === "over" ? "above" : "below"} the line`
                      : `No lean: projects ${ou.projected.toFixed(1)}, right on ${ou.line}`}
                    {ou.side && isCoinFlip(ou.edge) && " (coin flip)"}
                    {ou.outcome && game.final && (
                      <span className={`ou-result ${ou.outcome}`}>
                        {" "}· {ou.outcome === "win" ? "hit" : ou.outcome === "loss" ? "missed" : "push"},{" "}
                        {game.final.home + game.final.away} scored
                      </span>
                    )}
                    <span className="source"> · from the projected total, not tracked in the record</span>
                  </dd>
                </>
              )}

              {/* Only a played game has a closing line. Before kickoff this
                  field is the current consensus, and calling it "closing" makes
                  the page assert something it cannot know yet -- which is also
                  why CLV reads 0.0 on ungraded picks. */}
              <dt>{game.final ? "Closing line" : "Current line"}</dt>
              <dd>
                {game.closing_spread_home === null
                  ? "—"
                  : `${game.home_team} ${signed(-game.closing_spread_home)}`}
                {game.closing_total !== null && ` · O/U ${game.closing_total}`}
                <span className="source">
                  {game.final ? " · nflverse" : " · nflverse consensus, not a book"}
                </span>
              </dd>

              {score && (
                <>
                  <dt>Final</dt>
                  <dd>{score}</dd>
                </>
              )}

              {r && (
                <>
                  <dt>Result</dt>
                  <dd>
                    {r.pick_result} · {units(r.profit_units)}
                  </dd>
                  <dt>CLV</dt>
                  <dd>
                    {clv(r.clv_points)} pts
                    <span className="source"> · the line at pick vs the close; positive means we got the better number</span>
                  </dd>
                </>
              )}

              <dt>Referee</dt>
              <dd>{game.referee ?? "—"}</dd>

              <dt>Coaches</dt>
              <dd>
                {game.away_coach} / {game.home_coach}
              </dd>

              <dt>Run</dt>
              <dd>
                {p.run_label} · {new Date(p.created_at).toLocaleString("en-US", {
                  dateStyle: "medium",
                  timeStyle: "short",
                })}
              </dd>

              <dt>Model</dt>
              <dd>{p.model}</dd>
            </dl>

            {game.unit_ratings && <MatchupTables ratings={game.unit_ratings} />}
            {game.head_to_head && <HeadToHeadTable h2h={game.head_to_head} />}
            {p.decision_table && p.decision_table.length > 0 && (
              <DecisionTable rows={p.decision_table} pickSide={p.pick_side} />
            )}
            {game.factors && (
              <FactorPanel
                factors={game.factors}
                homeTeam={game.home_team}
                awayTeam={game.away_team}
              />
            )}

            {p.key_factors.length > 0 && (
              <div className="factors">
                {p.key_factors.map((f) => (
                  <span key={f}>{f}</span>
                ))}
              </div>
            )}

            {p.data_gaps.length > 0 && (
              <div className="gaps">
                <h3 className="section">
                  Data gaps at prediction time ({p.data_gaps.length})
                </h3>
                <ul>
                  {p.data_gaps.map((g) => (
                    <li key={g}>{g}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        ) : (
          <div className="empty">
            <p>No prediction stored for this game.</p>
          </div>
        )}
      </div>
    </>
  );
}
