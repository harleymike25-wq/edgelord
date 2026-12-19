import Link from "next/link";

import {
  describePick,
  edgeOn,
  finalScore,
  fmt,
  isCoinFlip,
  kickoff,
  marketCall,
  projectedResult,
  titleCase,
  totalLean,
  units,
} from "@/lib/format";
import type { Game, Prediction } from "@/lib/types";

export function PickBadge({ game }: { game: Game }) {
  const p = game.prediction;
  const label = describePick(game, p);
  // Once graded, the badge carries the outcome rather than the conviction.
  const tone = game.result
    ? game.result.pick_result
    : !p
      ? "none"
      : p.conviction === "best_bet"
        ? "best"
        : p.conviction === "coin_flip"
          ? "flip"
          : p.conviction === "pass" || p.pick_type === "pass"
            ? "pass"
            : "lean";
  return <span className={`pick ${tone}`}>{label}</span>;
}

/**
 * Every pick shows its tier. Coin flips are under a point off the line: the
 * model thinks the number is right and named a side because it must. A lean is
 * a point or more, short of the best-bet bar.
 */
export function ConvictionTag({ conviction }: { conviction?: string }) {
  if (conviction === "best_bet") return <span className="best-bet">BEST BET</span>;
  if (conviction === "coin_flip") return <span className="coin-flip">COIN FLIP</span>;
  if (conviction === "lean") return <span className="lean-tag">LEAN</span>;
  return null;
}

/**
 * Bet it now, or wait for a better number. Shown only before the game is
 * played, and only when there is a call to make: most picks are "no rush".
 */
export function TimingTag({ game, withReason = false }: { game: Game; withReason?: boolean }) {
  const t = game.prediction?.timing;
  if (!t || game.result || finalScore(game)) return null;
  if (t.action !== "bet_now" && t.action !== "wait") return null;
  const tag = (
    <span className={`timing-tag ${t.action}`} title={t.reason}>
      {t.action === "bet_now" ? "BET EARLY" : "WAIT ON THE NUMBER"}
    </span>
  );
  if (!withReason) return tag;
  return (
    <p className="timing-line">
      {tag} {t.reason}
    </p>
  );
}

export function GameCard({ game, watch }: { game: Game; watch?: boolean }) {
  const p = game.prediction;
  const score = finalScore(game);

  return (
    <Link href={`/game/${game.game_id}`} className="card">
      <div className="top">
        <div>
          <div className="matchup">
            {game.away_team} at {game.home_team}
          </div>
          <div className="when">
            {kickoff(game)}
            {game.divisional ? " · divisional" : ""}
          </div>
          <MarketNote game={game} />
          {p && <div className="market-note">Model · {projectedResult(game, p)}</div>}
        </div>
        <div className="pick-stack">
          <ConvictionTag conviction={p?.conviction} />
          {watch && <span className="timing-tag wait">Watchlist</span>}
          {p?.conviction === "coin_flip" && <span className="edge-note">Shadow policy · pass</span>}
          <PickBadge game={game} />
          <TimingTag game={game} />
          {p?.calibrated && (
            <div className="conf-pct">{p.calibrated.pct}% prior wins · n={p.calibrated.n}</div>
          )}
          {p && <EdgeNote p={p} />}
          <TotalNote game={game} />
          {game.result && (
            <div className="conf">{units(game.result.profit_units)}</div>
          )}
        </div>
      </div>

      {/* The headline if we have one, otherwise fall back to the opening of
          the write-up. Older predictions predate the headline field. */}
      {p && (
        <p className="excerpt">
          {p.headline || truncate(firstParagraph(p.paragraph), 190)}
        </p>
      )}

      {game.recheck && (
        <p className="stale">Inputs changed since this pick: {game.recheck.reasons[0]}
          {game.recheck.reasons.length > 1 ? ` (+${game.recheck.reasons.length - 1} more)` : ""}
        </p>
      )}

      {score && <div className="scoreline">Final {score}</div>}
    </Link>
  );
}

/** How far the projection beat the line. The tier itself is the ConvictionTag. */
export function EdgeNote({ p }: { p: Prediction }) {
  if (p.edge === null || p.edge === undefined) return null;
  return <div className={`edge-note ${isCoinFlip(p.edge) ? "flip" : ""}`}>edge {edgeOn(p)}</div>;
}

const OUTCOME_MARK = { win: "✓", loss: "✗", push: "push" } as const;

/**
 * The untracked over/under lean beside a spread pick, green or red once the
 * final is in. Graded here from the score, so it never needs a separate step.
 */
export function TotalNote({ game }: { game: Game }) {
  const t = totalLean(game, game.prediction);
  if (!t) return null;
  return (
    <div className={`total-note ${t.outcome ?? ""}`}>
      {t.side ? `${titleCase(t.side)} ${fmt(t.line)}` : `Even at ${fmt(t.line)}`}
      {t.outcome && ` ${OUTCOME_MARK[t.outcome]}`}
    </div>
  );
}

/**
 * The market's own prediction of who wins, in words, graded straight-up once
 * the final is in. Shown beside the pick so the bot's call can be read
 * against the number it is betting into.
 */
export function MarketNote({ game }: { game: Game }) {
  const m = marketCall(game);
  if (!m) return null;
  const by = m.margin === 0 ? "" : ` by ${fmt(m.margin)}`;
  const chance = m.winProb === null ? "" : ` · ${Math.round(m.winProb * 100)}% chance`;

  if (!game.final) {
    return (
      <div className="market-note">
        {m.favourite ? `Market says ${m.favourite} wins${by}${chance}` : "Market says it's a toss-up"}
      </div>
    );
  }
  const result =
    m.winner === null ? "tie" : `${m.winner} won ${OUTCOME_MARK[m.outcome ?? "push"]}`;
  return (
    <div className={`market-note ${m.outcome ?? ""}`}>
      {m.favourite ? `Market said ${m.favourite}${by}` : "Market said toss-up"} · {result}
    </div>
  );
}

/** Every change that flagged the pick, for the game page. */
export function RecheckBanner({ game }: { game: Game }) {
  if (!game.recheck) return null;
  return (
    <div className="banner">
      <strong>Inputs changed since this pick, not rerun yet.</strong>
      <ul>
        {game.recheck.reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </div>
  );
}

function firstParagraph(s: string): string {
  return s.split(/\n\s*\n/)[0];
}

function truncate(s: string, n: number): string {
  if (s.length <= n) return s;
  const cut = s.slice(0, n);
  return `${cut.slice(0, cut.lastIndexOf(" "))}…`;
}
