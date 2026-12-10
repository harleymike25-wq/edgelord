// Run from the repo root with Node 22.13+:
// node bot/scripts/backtest_blind_v9.cjs [path-to-edgelord.db]
// Replays saved decisions from a read-only SQLite connection. No model calls.

const assert = require("node:assert/strict");
const path = require("node:path");
const { DatabaseSync } = require("node:sqlite");

const database = new DatabaseSync(
  process.argv[2] ?? path.join(__dirname, "../data/edgelord.db"),
  { readOnly: true },
);
const rows = database.prepare(`
  SELECT p.id, p.game_id, g.home_team, g.away_team, g.week,
    p.predictor_version, p.factor_points, p.projected_margin, p.projected_total,
    p.pick_type, p.pick_side, p.line_at_pick, p.price_at_pick, p.conviction,
    f.payload, r.home_score, r.away_score, r.closing_line AS closing_spread, r.closing_total,
    r.pick_result, r.profit_units, r.clv_points
  FROM predictions p
  JOIN games g USING (game_id)
  JOIN features f ON f.id = p.features_id
  LEFT JOIN results r ON r.prediction_id = p.id
  WHERE g.season = 2026 AND p.run_label = 'blind' AND p.superseded_by IS NULL
  ORDER BY g.week, p.created_at, p.id
`).all();
database.close();

const round = (value, digits = 2) => Number(value.toFixed(digits));
const overlap = ["pass_game", "run_game", "pressure", "form"];

// Python 3.12's float sum uses compensated summation before rounding.
function compensatedSum(values) {
  let sum = 0;
  let correction = 0;
  for (const value of values) {
    const next = sum + value;
    correction += Math.abs(sum) >= Math.abs(value)
      ? (sum - next) + value : (value - next) + sum;
    sum = next;
  }
  return sum + correction;
}

function prepare(row) {
  const { market } = JSON.parse(row.payload);
  const factors = JSON.parse(row.factor_points);
  const points = Object.fromEntries(Object.entries(factors.raw).map(([key, value]) => [
    key, factors.multipliers ? round(value * (factors.multipliers[key] ?? 1), 3) : value,
  ]));
  const official = {
    type: row.pick_type, side: row.pick_side, line: row.line_at_pick, price: row.price_at_pick,
  };
  assert.ok(Number.isFinite(official.line), row.game_id);
  assert.ok(Number.isFinite(market.current_spread_home), row.game_id);
  return { ...row, market, points, official };
}

function margin(row, coreWeight, overlapWeight) {
  const core = row.points.team_strength + row.points.home_field;
  const total = round(compensatedSum(Object.values(row.points)));
  const overlapPoints = overlap.reduce((sum, key) => sum + row.points[key], 0);
  const line = row.market.current_spread_home;
  const projection = line + coreWeight * (core - line) + (total - core);
  return round(projection - (1 - overlapWeight) * overlapPoints);
}

function choose(row, projection, includeTotals = true) {
  const market = row.market;
  const spreadEdge = projection - market.current_spread_home;
  const totalEdge = Number.isFinite(market.current_total) && Number.isFinite(row.projected_total)
    ? row.projected_total - market.current_total
    : 0;
  if (includeTotals && round(Math.abs(totalEdge)) >= 7
      && round(Math.abs(totalEdge)) > round(Math.abs(spreadEdge))) {
    const over = totalEdge > 0;
    const quote = market.best_available?.[over ? "best_over" : "best_under"];
    return { type: "total", side: over ? "over" : "under",
      line: quote?.line ?? market.current_total, price: quote?.price ?? null };
  }
  const home = (spreadEdge || projection) >= 0;
  const quote = market.best_available?.[home ? "best_home_spread" : "best_away_spread"];
  return { type: "spread", side: home ? row.home_team : row.away_team,
    line: quote?.line ?? (home ? 1 : -1) * market.current_spread_home,
    price: quote?.price ?? null };
}

function settle(row, bet) {
  const homeMargin = row.home_score - row.away_score;
  const home = bet.side === row.home_team;
  const over = bet.side === "over";
  const spread = bet.type === "spread";
  const result = spread ? (home ? homeMargin : -homeMargin) - bet.line
    : (over ? 1 : -1) * (row.home_score + row.away_score - bet.line);
  const price = bet.price ?? -110;
  const profit = result > 0 ? (price > 0 ? price / 100 : 100 / -price) : result < 0 ? -1 : 0;
  const close = spread ? row.closing_spread : row.closing_total;
  const clv = close == null ? null : spread ? (home ? close : -close) - bet.line
    : (over ? 1 : -1) * (close - bet.line);
  return { outcome: result > 0 ? "win" : result < 0 ? "loss" : "push", profit, clv };
}

function score(rows, select) {
  const results = rows.map(row => ({ row, bet: select(row) })).filter(({ bet }) => bet);
  const outcomes = { win: 0, loss: 0, push: 0 };
  let profit = 0;
  let changes = 0;
  const clv = [];
  for (const { row, bet } of results) {
    const result = settle(row, bet);
    outcomes[result.outcome]++;
    profit += result.profit;
    if (bet.type !== row.official.type || bet.side !== row.official.side) changes++;
    if (result.clv != null) clv.push(result.clv);
  }
  return {
    plays: results.length, passes: rows.length - results.length, changes,
    record: Object.values(outcomes).join("-"), units: round(profit),
    roi_pct: outcomes.win + outcomes.loss ? round(100 * profit / (outcomes.win + outcomes.loss), 1) : null,
    avg_clv: clv.length ? round(clv.reduce((sum, points) => sum + points, 0) / clv.length) : null,
    clv_count: clv.length,
  };
}

function errors(rows, actual, projected) {
  const differences = rows.map(row => projected(row) - actual(row));
  const mae = differences.reduce((sum, error) => sum + Math.abs(error), 0) / rows.length;
  const mse = differences.reduce((sum, error) => sum + error ** 2, 0) / rows.length;
  return { games: rows.length, mae: round(mae), rmse: round(Math.sqrt(mse)) };
}

const exact = rows.filter(row => row.predictor_version?.startsWith("blind-v9+")).map(prepare);
const graded = exact.filter(row => row.pick_result != null);
assert.ok(graded.length, "No graded blind-v9 rows");
for (const row of exact) {
  assert.equal(margin(row, 0.5, 1), row.projected_margin, row.game_id);
  assert.deepEqual(choose(row, row.projected_margin), row.official, row.game_id);
  if (row.pick_result == null) continue;
  const result = settle(row, row.official);
  assert.equal(result.outcome, row.pick_result, row.game_id);
  assert.equal(round(result.profit, 4), row.profit_units, row.game_id);
  assert.equal(result.clv == null ? null : round(result.clv), row.clv_points, row.game_id);
}
console.log(`Verified ${exact.length} stored margins and picks, ${graded.length} grades.`);

const official = row => row.official;
const passCoinFlips = row => row.conviction === "coin_flip" ? null : official(row);
const passTotals = row => row.pick_type === "total" ? null : official(row);
const trimOverlap = row => margin(row, 0.5, 0.5);
const marketCore = row => margin(row, 0, 1);
const shrink = row => round((row.projected_margin + row.market.current_spread_home) / 2);
const policies = {
  "Blind-v9": official,
  "Pass coin flips": passCoinFlips,
  "Pass totals": passTotals,
  "Replace totals with spread": row => choose(row, row.projected_margin, false),
  "Half weight on pass/run/pressure/form": row => choose(row, trimOverlap(row)),
  "Market sets team strength + home field": row => choose(row, marketCore(row)),
};
for (const week of ["All", ...new Set(graded.map(row => row.week))]) {
  const sample = week === "All" ? graded : graded.filter(row => row.week === week);
  console.log(`\nBlind-v9 betting replay, ${typeof week === "number" ? "week " : ""}${week}`);
  console.table(Object.fromEntries(Object.entries(policies).map(([key, select]) => [key, score(sample, select)])));
}

const earlier = rows.filter(row => row.week < graded[0].week && row.pick_result != null).map(prepare);
if (earlier.length) {
  console.log("\nEarlier blind versions, filtering their original published picks");
  console.table({
    "Published": score(earlier, official),
    "Pass coin flips": score(earlier, passCoinFlips),
    "Coin flips only": score(earlier, row => row.conviction === "coin_flip" ? official(row) : null),
  });
}

console.log("\nBlind-v9 margin accuracy");
const actual = row => row.home_score - row.away_score;
console.table({
  "Market at pick": errors(graded, actual, row => row.market.current_spread_home),
  "Blind-v9": errors(graded, actual, row => row.projected_margin),
  "Half weight on pass/run/pressure/form": errors(graded, actual, trimOverlap),
  "Market sets team strength + home field": errors(graded, actual, marketCore),
  "Half of blind-v9 disagreement with market": errors(graded, actual, shrink),
});

console.log("\nBlind-v9 total accuracy");
const totalRows = graded.filter(row =>
  Number.isFinite(row.market.current_total) && Number.isFinite(row.projected_total));
const actualTotal = row => row.home_score + row.away_score;
if (totalRows.length) console.table({
  "Market at pick": errors(totalRows, actualTotal, row => row.market.current_total),
  "Blind-v9": errors(totalRows, actualTotal, row => row.projected_total),
});
