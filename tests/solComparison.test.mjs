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

test("legacy reviews cannot vote as a blind forecast", () => {
  assert.equal(sol.sameLine, true);
  assert.equal(aiVsStats(panel, "spread"), false);
  assert.equal(solReview({ ...game, review: null }), null);
  assert.equal(solReview({ ...game, consensus: { ...panel, line: 7 } }).sameLine, false);
});

test("both independent forecasts must oppose all statistical forecasts", () => {
  const full = { ...votes, Sol: 1 };
  for (const market of ["spread", "winner", "totals"]) {
    assert.equal(aiVsStats({ [market]: { votes: full } }, market), true);
    for (const change of [{ Ridge: 0 }, { Blend: 1 }, { Efficiency: undefined }, { Sol: -1 }, { Edgelord: -1 }]) {
      assert.equal(aiVsStats({ [market]: { votes: { ...full, ...change } } }, market), false);
    }
  }
});

test("duel record scores 2-2 splits even when there is no consensus call", () => {
  const rows = [1, 1, -1, 0, null].map(actual_side => ({
    panel: { spread: { votes: { ...votes, Sol: 1 }, actual_side, outcome: null } },
  }));
  rows.push({ panel });
  assert.deepEqual(duelRecord(rows, "spread"), { ai: 2, stats: 1, pushes: 1, pending: 1 });
});

test("Sol's own picks are graded beside Edgelord's, overall and on splits", async () => {
  const { solHeadToHead } = await import("../lib/solComparison.ts");
  const g = (pick, res, side, blind) => ({
    prediction: { pick_side: pick }, result: res ? { pick_result: res } : null,
    sol_v1: { side, blind_result: blind },
  });
  const h = solHeadToHead([
    g("KC", "win", "KC", "win"),       // agree, both win
    g("SEA", "loss", "PHI", "win"),    // split, Sol right
    g("GB", "win", "MIA", "loss"),     // split, Edgelord right
    g("PIT", "loss", "BAL", "win"),    // split, Sol right
    g("NE", null, "KC", null),         // split, pending
    g("DEN", "win", "pass", null),     // Sol passed: left out
    { prediction: { pick_side: "LA" }, result: { pick_result: "win" } }, // no Sol forecast
  ]);
  assert.equal(h.games, 5);
  assert.equal(h.splits, 4);
  assert.deepEqual([h.sol.wins, h.sol.losses, h.sol.pending], [3, 1, 1]);
  assert.deepEqual([h.edgelord.wins, h.edgelord.losses, h.edgelord.pending], [2, 2, 1]);
  assert.deepEqual([h.solSplits.wins, h.solSplits.losses], [2, 1]);
  assert.deepEqual([h.edgelordSplits.wins, h.edgelordSplits.losses], [1, 2]);
  assert.equal(h.sol.units, 1.73);
  assert.equal(h.edgelord.units, -0.18);
});
