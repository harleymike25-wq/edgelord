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
