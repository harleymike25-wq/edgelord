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
