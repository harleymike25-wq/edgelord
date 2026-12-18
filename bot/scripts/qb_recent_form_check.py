"""Does a QB's recent form, beyond his season-to-date form, predict results against the line?

For every regular-season game 2017-2026 with a line and a final score:
  ats      = home margin - spread_line (nflverse: spread_line is the home margin the market expects)
  season   = starter's EPA/dropback this season before the game
  recent   = starter's EPA/dropback over his last 4 games this season before the game
  delta    = recent - season   (the "he's been better lately" signal)
Each is home minus away. Regress ats on delta (and on season). Positive slope on
delta = the market under-reacts to recent QB form.

Then the 2026 blind picks: does delta explain (actual margin - projected margin)?
"""
import sqlite3
import sys

import numpy as np
import polars as pl

DB = "data/edgelord.db"
N_RECENT, MIN_RECENT, MIN_SEASON = 4, 60, 150

frames = []
for y in range(2016, 2027):
    frames.append(
        pl.scan_parquet(f"data/cache/pbp_{y}.parquet")
        .filter((pl.col("qb_dropback") == 1) & pl.col("passer_id").is_not_null()
                & pl.col("epa").is_not_null() & (pl.col("season_type") == "REG"))
        .group_by("game_id", "season", "week", "posteam", "passer_id")
        .agg(pl.len().alias("db"), pl.col("epa").sum().alias("epa"))
        .collect())
qg = pl.concat(frames)

# Starter per team-game = most dropbacks.
starter = (qg.sort("db", descending=True)
           .group_by("game_id", "posteam").first()
           .select("game_id", "season", "week", "posteam", "passer_id"))

# Pregame form for each starter: his own prior games this season.
rows = {}
by_qb = {}
for r in qg.sort("season", "week").iter_rows(named=True):
    by_qb.setdefault((r["passer_id"], r["season"]), []).append(r)
for s in starter.iter_rows(named=True):
    hist = [g for g in by_qb.get((s["passer_id"], s["season"]), []) if g["week"] < s["week"]]
    sdb = sum(g["db"] for g in hist)
    rec = hist[-N_RECENT:]
    rdb = sum(g["db"] for g in rec)
    if sdb < MIN_SEASON or rdb < MIN_RECENT:
        continue
    season = sum(g["epa"] for g in hist) / sdb
    recent = sum(g["epa"] for g in rec) / rdb
    rows[(s["game_id"], s["posteam"])] = (season, recent)

c = sqlite3.connect(DB)
# The database only holds 2024 on; the cached schedules go back to 2002.
games = (pl.concat([pl.read_parquet(f"data/cache/schedules_{y}.parquet",
                                    columns=["game_id", "season", "game_type", "home_team",
                                             "away_team", "home_score", "away_score",
                                             "spread_line"])
                    for y in range(2017, 2027)], how="diagonal_relaxed")
         .filter((pl.col("game_type") == "REG") & pl.col("home_score").is_not_null()
                 & pl.col("spread_line").is_not_null())
         .select("game_id", "season", "home_team", "away_team", "home_score",
                 "away_score", "spread_line").rows())

X, Y, S = [], [], []
for gid, season, h, a, hs, as_, line in games:
    if (gid, h) not in rows or (gid, a) not in rows:
        continue
    hs_, hr = rows[(gid, h)]
    as2, ar = rows[(gid, a)]
    X.append((hr - hs_) - (ar - as2))
    S.append(hs_ - as2)
    Y.append((hs - as_) - line)
X, Y, S = map(np.array, (X, Y, S))


def ols(cols, y):
    A = np.column_stack([np.ones(len(y))] + cols)
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ b
    s2 = resid @ resid / (len(y) - A.shape[1])
    se = np.sqrt(np.diag(s2 * np.linalg.inv(A.T @ A)))
    return b[1:], se[1:]


print(f"games 2017-2026 with both starters qualifying: {len(Y)}")
print(f"delta sd {X.std():.3f} EPA/db; ATS sd {Y.std():.2f}")
b, se = ols([X], Y)
print(f"ATS ~ recent-minus-season delta: {b[0]:+.2f} pts per EPA/db (se {se[0]:.2f})")
b, se = ols([X, S], Y)
print(f"ATS ~ delta + season diff:      delta {b[0]:+.2f} (se {se[0]:.2f}), season {b[1]:+.2f} (se {se[1]:.2f})")

# Betting it: side with the bigger positive delta, by size of gap.
for cut in (0.1, 0.2, 0.3):
    m = np.abs(X) >= cut
    win = ((np.sign(X[m]) * Y[m]) > 0).sum()
    loss = ((np.sign(X[m]) * Y[m]) < 0).sum()
    print(f"  back the hotter QB when |delta| >= {cut}: {win}-{loss} ({win / max(1, win + loss):.3f})")

# Per-era stability.
seasons = np.array([g[1] for g in games if (g[0], g[2]) in rows and (g[0], g[3]) in rows])
for lo, hi in ((2017, 2020), (2021, 2023), (2024, 2026)):
    m = (seasons >= lo) & (seasons <= hi)
    b, se = ols([X[m]], Y[m])
    print(f"  {lo}-{hi}: n={m.sum()} slope {b[0]:+.2f} (se {se[0]:.2f})")

# 2026 blind picks: residual vs the predictor's own projection.
picks = c.execute(
    "SELECT p.game_id, g.home_team, g.away_team, g.home_score - g.away_score, p.projected_margin, "
    "g.spread_line, p.pick_side "
    "FROM predictions p JOIN games g USING(game_id) JOIN results r ON r.prediction_id = p.id "
    "WHERE p.superseded_by IS NULL AND p.run_label = 'blind' AND p.pick_type = 'spread'").fetchall()
px, py, pats = [], [], []
for gid, h, a, margin, proj, line, side in picks:
    if (gid, h) not in rows or (gid, a) not in rows:
        continue
    hs_, hr = rows[(gid, h)]
    as2, ar = rows[(gid, a)]
    px.append((hr - hs_) - (ar - as2))
    py.append(margin - proj)
    pats.append((margin - line) * (1 if side == h else -1))
px, py = np.array(px), np.array(py)
print(f"\n2026 blind spread picks with both starters qualifying: {len(py)} of {len(picks)}")
if len(py) > 5:
    b, se = ols([px], py)
    print(f"(actual - projected margin) ~ delta: {b[0]:+.2f} pts per EPA/db (se {se[0]:.2f})")
sys.stdout.flush()
