"""Frozen score model and 50/50 market blend. Positive margin favours home.

Only completed prior weeks before the pick date enter training. Replay never
writes forecasts. Production reruns keep their own pairing by prediction ID.
"""
from datetime import date, datetime, timedelta, timezone
from math import erf, sqrt
from statistics import mean
from zoneinfo import ZoneInfo

import numpy as np

from . import track

RECIPE = "score-ridge-v1"
ET = ZoneInfo("America/New_York")
EDGE = 2.0

_QUERY = """
SELECT g.*, p.id pid, p.created_at, p.projected_margin live_margin,
       p.projected_total live_total, p.predictor_version,
       json_extract(f.payload, '$.market.current_spread_home') market,
       json_extract(f.payload, '$.market.current_total') points,
       b.margin, b.total, b.training_games, b.captured_at,
       b.market_margin, b.market_total
FROM predictions p JOIN games g ON g.game_id=p.game_id
JOIN features f ON f.id=p.features_id
LEFT JOIN benchmark_forecasts b ON b.prediction_id=p.id AND b.recipe=?
WHERE p.superseded_by IS NULL AND p.run_label != 'backtest'
  AND g.game_type='REG' AND p.projected_margin IS NOT NULL
  AND p.projected_total IS NOT NULL AND json_valid(f.payload)
"""


def fit(conn, game):
    # Use local wall dates for the bot's historical naive timestamps.
    cutoff = min(game["created_at"][:10], game["gameday"])
    history = conn.execute("""
        SELECT * FROM games WHERE game_type='REG' AND gameday < ?
        AND season >= ? AND (season < ? OR (season=? AND week < ?))
        AND home_score IS NOT NULL AND away_score IS NOT NULL
        ORDER BY gameday, game_id
    """, (cutoff, game["season"] - 2, game["season"], game["season"], game["week"])).fetchall()
    if len(history) < 128:
        return None
    teams = sorted({r[k] for r in history for k in ("home_team", "away_team")})
    index = {t: i for i, t in enumerate(teams)}
    size = 2 + 2 * len(teams)

    def features(r, home):
        # Shared scoring level, venue, team attack and opponent points allowed.
        x = np.zeros(size)
        x[0] = 1
        x[1] = 0 if r["location"] == "Neutral" else (1 if home else -1)
        a, d = r["home_team"], r["away_team"]
        if not home:
            a, d = d, a
        if a in index:
            x[2 + index[a]] = 1
        if d in index:
            x[2 + len(teams) + index[d]] = 1
        return x

    x, y = [], []
    day = date.fromisoformat(game["gameday"])
    for r in history:
        age = (day - date.fromisoformat(r["gameday"])).days
        weight = sqrt(0.5 ** (age / 180))
        for home in (True, False):
            x.append(features(r, home) * weight)
            y.append(r["home_score" if home else "away_score"] * weight)
    x = np.asarray(x)
    penalty = np.diag([0, 2] + [8] * (size - 2))
    coef = np.linalg.solve(x.T @ x + penalty, x.T @ y)
    h, a = (float(features(game, side) @ coef) for side in (True, False))
    return round(h - a, 4), round(h + a, 4), len(history)


def try_capture(conn, pid):
    """An experiment must never discard an official pick."""
    try:
        capture(conn, pid)
    except Exception:
        import logging
        logging.getLogger(__name__).exception("Benchmark skipped for prediction %s", pid)


def capture(conn, pid):
    r = conn.execute(_QUERY + " AND p.id=?", (RECIPE, pid)).fetchone()
    if not r or r["captured_at"] or None in (r["market"], r["points"], r["gametime"]):
        return 0
    kickoff = datetime.fromisoformat(f"{r['gameday']}T{r['gametime']}").replace(tzinfo=ET)
    if (r["home_score"] is not None or r["away_score"] is not None
            or datetime.now(ET) >= kickoff or r["created_at"][:16] >= kickoff.isoformat()[:16]):
        return 0
    forecast = fit(conn, r)
    now = datetime.now(timezone.utc)
    if not forecast or now >= kickoff:
        return 0
    margin, total, n = forecast
    return conn.execute("""
        INSERT INTO benchmark_forecasts
        (prediction_id,recipe,captured_at,training_games,market_margin,market_total,margin,total)
        VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING
    """, (pid, RECIPE, now.isoformat(), n, r["market"], r["points"], margin, total)).rowcount


def capture_pending(conn, season):
    rows = conn.execute(_QUERY + " AND g.season=? AND g.home_score IS NULL AND b.margin IS NULL",
                        (RECIPE, season)).fetchall()
    return sum(capture(conn, r["pid"]) for r in rows)


def capture_week(conn, season):
    """First available line this Tuesday–Monday, even without an official pick."""
    now = datetime.now(ET)
    monday = now.date() + timedelta(days=(-now.weekday()) % 7)
    games = conn.execute("""
        SELECT g.* FROM games g WHERE season=? AND game_type='REG'
        AND gameday BETWEEN ? AND ? AND home_score IS NULL AND away_score IS NULL
        AND NOT EXISTS (SELECT 1 FROM weekly_forecasts w WHERE w.game_id=g.game_id AND w.recipe=?)
    """, (season, now.date().isoformat(), monday.isoformat(), RECIPE)).fetchall()
    added = 0
    for game in games:
        if not game["gametime"] or None in (game["spread_line"], game["total_line"]):
            print("Waiting for kickoff or market:", game["game_id"])
            continue
        kickoff = datetime.fromisoformat(f"{game['gameday']}T{game['gametime']}").replace(tzinfo=ET)
        if now >= kickoff:
            continue
        result = fit(conn, {**dict(game), "created_at": now.isoformat()})
        if not result:
            raise RuntimeError("Insufficient training history for " + game["game_id"])
        stamp = datetime.now(timezone.utc)
        if stamp >= kickoff:
            continue
        margin, total, n = result
        added += conn.execute("""
            INSERT INTO weekly_forecasts
            (game_id,recipe,captured_at,training_games,market_margin,market_total,margin,total)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING
        """, (game["game_id"], RECIPE, stamp.isoformat(), n, game["spread_line"],
              game["total_line"], margin, total)).rowcount
    return added


def weekly_report(conn, season, *, recipe=RECIPE):
    rows, pending = [], []
    for r in conn.execute("""
        SELECT g.*, w.* FROM weekly_forecasts w JOIN games g USING(game_id)
        WHERE g.season=? AND w.recipe=? ORDER BY gameday, gametime, g.game_id
    """, (season, recipe)):
        if recipe == RECIPE:
            forecasts = _forecasts(r["market_margin"], r["market_total"], r["margin"], r["total"])
        else:
            forecasts = {"Market": (r["market_margin"], r["market_total"]),
                         "Efficiency": (r["margin"], r["total"])}
        if None in (r["home_score"], r["away_score"]):
            pending.append(dict(game_id=r["game_id"], captured_at=r["captured_at"], forecasts=forecasts))
        else:
            rows.append((r, forecasts))
    return dict(recipe=recipe, games=len(rows), pending=pending,
                models={name: _metrics(rows, name) for name in rows[0][1]} if rows else {})


def _forecasts(line, total, m, t):
    return {"Market": (line, total), "Ridge": (m, t), "Blend": ((m + line) / 2, (t + total) / 2)}


def _metrics(rows, name):
    errors, totals, brier, clv = [], [], [], []
    reliability = []
    wins = losses = pushes = 0
    for r, forecasts in rows:
        margin, total = forecasts[name]
        actual = r["home_score"] - r["away_score"]
        line = forecasts["Market"][0]
        errors.append(abs(margin - actual))
        totals.append(abs(total - r["home_score"] - r["away_score"]))
        if actual:
            prob = (1 + erf(margin / (13.5 * sqrt(2)))) / 2
            brier.append((prob - int(actual > 0)) ** 2)
            if margin:
                reliability.append((max(prob, 1 - prob), int(actual * margin > 0)))
        if abs(margin - line) >= EDGE:
            side = 1 if margin > line else -1
            cover = side * (actual - line)
            wins += int(cover > 0)
            losses += int(cover < 0)
            pushes += int(cover == 0)
            if r["spread_line"] is not None:
                clv.append(side * (r["spread_line"] - line))
    units = wins * track.payout(-110) - losses
    bands = []
    for start in range(50, 100, 10):
        group = [(p, win) for p, win in reliability if start <= p * 100 < start + 10]
        if group:
            bands.append(dict(n=len(group), expected=round(mean(p for p, _ in group), 3),
                              observed=round(mean(w for _, w in group), 3)))
    return dict(calibration=bands, margin_mae=round(mean(errors), 2), total_mae=round(mean(totals), 2),
                brier=round(mean(brier), 4) if brier else None,
                record=f"{wins}-{losses}-{pushes}", units=round(units, 2),
                roi=round(units / (wins + losses), 4) if wins + losses else None,
                clv=round(mean(clv), 3) if clv else None, clv_n=len(clv))


def report(conn, season, *, replay=False):
    rows, pending, skipped = [], [], 0
    for r in conn.execute(_QUERY + " AND g.season=? ORDER BY g.gameday,g.game_id", (RECIPE, season)):
        final = None not in (r["home_score"], r["away_score"])
        if replay:
            if not final:
                continue
            if (not r["gametime"] or r["created_at"][:16] >= f"{r['gameday']}T{r['gametime']}"
                    or None in (r["market"], r["points"])):
                skipped += 1
                continue
            forecast = fit(conn, r)
            if not forecast:
                skipped += 1
                continue
            m, t, _ = forecast
            line, total = r["market"], r["points"]
        else:
            if not r["captured_at"]:
                skipped += 1
                continue
            m, t = r["margin"], r["total"]
            line, total = r["market_margin"], r["market_total"]
        forecasts = {**_forecasts(line, total, m, t), "Live": (r["live_margin"], r["live_total"])}
        if final:
            rows.append((r, forecasts))
        else:
            pending.append(dict(game_id=r["game_id"], captured_at=r["captured_at"],
                                forecasts=forecasts))
    return dict(recipe=RECIPE, replay=replay, games=len(rows), excluded=skipped, pending=pending,
                models={name: _metrics(rows, name) for name in rows[0][1]} if rows else {})
