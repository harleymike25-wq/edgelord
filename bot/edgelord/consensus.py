"""Compare saved pregame projections. No model calls or prediction writes."""
from . import benchmark
from .models import advanced

VOTERS = ("Edgelord", "Ridge", "Efficiency")
MODELS = (*VOTERS, "Blend")


def decision(projections, index, reference, actual):
    """Positive means home/over. An exact match abstains, missing data stays missing."""
    gaps = {name: round(pair[index] - reference, 6) for name, pair in projections.items()}
    votes = {name: (gap > 0) - (gap < 0) for name, gap in gaps.items()}
    positive = sum(v == 1 for v in votes.values())
    negative = sum(v == -1 for v in votes.values())
    # Blend includes Ridge by construction. Display it, but do not give it a second vote.
    core = [votes.get(name) for name in VOTERS]
    complete = len(votes) == len(MODELS)
    side = (core.count(1) >= 2) - (core.count(-1) >= 2) if complete else 0
    if not complete:
        group = "Incomplete"
    elif positive and negative:
        group = "Split"
    elif max(positive, negative) == len(MODELS):
        group = "Unanimous"
    else:
        group = "On line"
    outcome = None
    if actual is not None and side:
        delta = side * (actual - reference)
        outcome = "win" if delta > 0 else "loss" if delta < 0 else "push"
    return dict(group=group, side=side, votes=votes, outcome=outcome,
                span=round(max(gaps.values()) - min(gaps.values()), 4))


def panels(conn, season):
    """Use the standing pick's saved market, then the weekly line if unpaired."""
    rows = conn.execute("""
        SELECT g.game_id, g.home_score, g.away_score,
               p.projected_margin live, p.projected_total points,
               b.market_margin live_line, b.market_total live_total,
               w.margin ridge, w.total ridge_total, w.market_margin ridge_line,
               w.market_total ridge_points, e.margin efficiency, e.total efficiency_total,
               e.market_margin efficiency_line, e.market_total efficiency_points
        FROM games g
        LEFT JOIN predictions p ON p.game_id=g.game_id AND p.superseded_by IS NULL
             AND p.run_label!='backtest'
        LEFT JOIN benchmark_forecasts b ON b.prediction_id=p.id AND b.recipe=?
        LEFT JOIN weekly_forecasts w ON w.game_id=g.game_id AND w.recipe=?
        LEFT JOIN weekly_forecasts e ON e.game_id=g.game_id AND e.recipe=?
        WHERE g.season=? AND g.game_type='REG'
          AND (b.prediction_id IS NOT NULL OR w.game_id IS NOT NULL OR e.game_id IS NOT NULL)
    """, (benchmark.RECIPE, benchmark.RECIPE, advanced.RECIPE, season))
    result = {}
    for r in rows:
        forecasts, markets = {}, {}
        if None not in (r["live_line"], r["live"], r["points"]):
            forecasts["Edgelord"] = (r["live"], r["points"])
            markets["Edgelord"] = (r["live_line"], r["live_total"])
        if r["ridge"] is not None:
            weekly = benchmark._forecasts(r["ridge_line"], r["ridge_points"], r["ridge"], r["ridge_total"])
            markets["Ridge"] = weekly.pop("Market")
            forecasts.update(weekly)
        if r["efficiency"] is not None:
            forecasts["Efficiency"] = (r["efficiency"], r["efficiency_total"])
            markets["Efficiency"] = (r["efficiency_line"], r["efficiency_points"])
        if not markets:
            continue
        source = next(iter(markets))
        line, total = markets[source]
        h, a = r["home_score"], r["away_score"]
        margin, points = (None, None) if None in (h, a) else (h - a, h + a)
        result[r["game_id"]] = dict(
            forecasts=forecasts, source=source, line=line, total=total,
            moved=len(set(markets.values())) > 1,
            winner=decision(forecasts, 0, 0, margin),
            spread=decision(forecasts, 0, line, margin),
            totals=decision(forecasts, 1, total, points),
        )
    return result
