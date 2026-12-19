import assert from "node:assert/strict";
import test from "node:test";
import { aiVsStats, duelRecord, solReview } from "../lib/solComparison.ts";

const votes = { Edgelord: 1, Ridge: -1, Efficiency: -1, Blend: -1 };
const panel = { line: 6.5, total: 44, spread: { votes }, totals: { votes } };
const game = {
  home_team: "TB", away_team: "NO", consensus: panel,
  prediction: { pick_type: "spread", pick_side: "TB", line_at_pick: 6.5 },
  review: { side: "TB", confidence: 54, agrees: true, edgelord_side: "TB" },
};
const sol = solReview(game);

test("a review applies only to its own market and line", () => {
  assert.equal(aiVsStats(panel, sol, "spread"), true);
  assert.equal(aiVsStats(panel, sol, "winner"), false);
  assert.equal(aiVsStats(panel, sol, "totals"), false);
  assert.equal(solReview({ ...game, review: null }), null);
  assert.equal(aiVsStats(panel, null, "spread"), false);
  assert.equal(aiVsStats(panel, solReview({ ...game, consensus: { ...panel, line: 7 } }), "spread"), false);
});

test("away picks, disagreement and overrides preserve the original review", () => {
  const away = solReview({ ...game, prediction: { pick_type: "spread", pick_side: "NO", line_at_pick: -6.5 },
    review: { side: "NO", edgelord_side: "TB", overruled: true } });
  assert.equal(away.side, -1);
  assert.equal(away.sameLine, true);
  assert.equal(away.agrees, false);
  assert.equal(aiVsStats(panel, away, "spread"), false);
});

test("all three statistical forecasts must oppose both AIs", () => {
  for (const change of [{ Ridge: 0 }, { Blend: 1 }, { Efficiency: undefined }, { Edgelord: -1 }]) {
    assert.equal(aiVsStats({ spread: { votes: { ...votes, ...change } } }, sol, "spread"), false);
  }
  assert.equal(aiVsStats(panel, { ...sol, agrees: false }, "spread"), false);
});

test("total reviews are scored independently", () => {
  const total = solReview({ ...game, prediction: { pick_type: "total", pick_side: "over", line_at_pick: 44 },
    review: { side: "over", edgelord_side: "over" } });
  assert.equal(aiVsStats(panel, total, "totals"), true);
  assert.equal(aiVsStats(panel, total, "spread"), false);
});

test("season record awards the right group and separates pushes and pending", () => {
  const rows = ["loss", "loss", "win", "push", null].map(outcome => ({ panel: { spread: { votes, outcome } }, sol }));
  rows.push({ panel, sol: null });
  assert.deepEqual(duelRecord(rows, "spread"), { ai: 2, stats: 1, pushes: 1, pending: 1 });
});
