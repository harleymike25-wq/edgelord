import type { Consensus, ConsensusMarket, Game } from "./types";

export type SolReview = {
  market: "spread" | "totals";
  side: 1 | -1;
  confidence: number | null;
  overruled: boolean;
  sameLine: boolean;
  agrees: boolean;
};

export function solReview(game: Pick<Game, "home_team" | "away_team" | "prediction" | "review" | "consensus">): SolReview | null {
  const { prediction: pick, review, consensus } = game;
  if (!review || !pick || !consensus || pick.pick_type === "pass") return null;
  const spread = pick.pick_type === "spread";
  const positive = spread ? game.home_team : "over";
  const negative = spread ? game.away_team : "under";
  if (review.side !== positive && review.side !== negative) return null;
  const line = pick.line_at_pick;
  // An override stores the spread from the new pick's perspective.
  const sameLine = line != null && (spread
    ? (pick.pick_side === game.home_team ? line : -line) === consensus.line
    : line === consensus.total);
  return {
    market: spread ? "spread" : "totals",
    side: review.side === positive ? 1 : -1,
    confidence: review.confidence,
    overruled: !!review.overruled,
    sameLine,
    agrees: review.edgelord_side ? review.side === review.edgelord_side : review.agrees,
  };
}

export function aiVsStats(panel: Consensus, market: ConsensusMarket) {
  const v = panel[market].votes;
  return !!v.Sol && v.Edgelord === v.Sol && v.Ridge === -v.Sol &&
    v.Efficiency === -v.Sol && v.Blend === -v.Sol;
}

export function duelRecord(rows: { panel: Consensus }[], market: ConsensusMarket) {
  const result = { ai: 0, stats: 0, pushes: 0, pending: 0 };
  for (const { panel } of rows) {
    if (!aiVsStats(panel, market)) continue;
    const { actual_side: actual, votes } = panel[market];
    if (actual == null) result.pending++;
    else if (actual === 0) result.pushes++;
    else if (actual === votes.Sol) result.ai++;
    else result.stats++;
  }
  return result;
}

export type Tally = { wins: number; losses: number; pushes: number; pending: number; units: number };

type Graded = "win" | "loss" | "push" | null | undefined;

function tally(grades: Graded[]): Tally {
  const t: Tally = { wins: 0, losses: 0, pushes: 0, pending: 0, units: 0 };
  for (const g of grades) {
    if (g === "win") { t.wins++; t.units += 10 / 11; }
    else if (g === "loss") { t.losses++; t.units -= 1; }
    else if (g === "push") t.pushes++;
    else t.pending++;
  }
  t.units = Math.round(t.units * 100) / 100;
  return t;
}

type H2HGame = {
  prediction: { pick_side: string } | null;
  result: { pick_result: Graded } | null;
  sol_v1?: { side: string; blind_result: Graded } | null;
};

/** Sol's locked, independent pick against Edgelord's official pick on the same
 * games, at the line Edgelord picked at, and on the games where they split. */
export function solHeadToHead(games: H2HGame[]) {
  const both = games.filter(g => g.sol_v1 && g.sol_v1.side !== "pass" && g.prediction);
  const split = both.filter(g => g.sol_v1!.side !== g.prediction!.pick_side);
  return {
    games: both.length,
    splits: split.length,
    sol: tally(both.map(g => g.sol_v1!.blind_result)),
    edgelord: tally(both.map(g => g.result?.pick_result)),
    solSplits: tally(split.map(g => g.sol_v1!.blind_result)),
    edgelordSplits: tally(split.map(g => g.result?.pick_result)),
  };
}
