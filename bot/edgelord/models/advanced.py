"""Play-level challenger. No lines, final-game weather or actual starter in X.

One update per completed team game. Emit every feature vector in a week
before ingesting any results from that week. Hold coefficients fixed through
the 2022-25 evaluation, then refit for forward use on prior seasons only.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import groupby
from operator import itemgetter

import numpy as np
import polars as pl

from .. import benchmark
from ..ratings import RELOCATED
from ..sources import nflverse, stadiums

RECIPE = "efficiency-v1"
FIRST = 2016
TEST = 2022
END = 2025
PENALTY = 120.0
# EPA, success, explosive passes/runs, sacks, hits, stuffed runs, dropback EPA.
PRIOR = np.array([0., .44, .095, .065, .14, .2, .04])


def aggregate(plays):
    """Count plays once, including scrambles, excluding kneels and spikes."""
    c = pl.col
    drop = c("qb_dropback") == 1
    run = (c("rush") == 1) & ~drop
    yards = c("yards_gained")
    valid = plays.filter(
        (c("season_type") == "REG") & (drop | run)
        & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)
        & c("posteam").is_not_null() & c("epa").is_finite()
    )
    return valid.group_by("game_id", "posteam").agg(
        c("epa").mean().alias("epa"),
        c("success").mean().alias("success"),
        ((drop & (yards >= 20)) | (run & (yards >= 10))).mean().alias("explosive"),
        c("sack").filter(drop).mean().alias("sacks"),
        c("qb_hit").filter(drop).mean().alias("hits"),
        (yards <= 0).filter(run).mean().alias("stuff"),
        c("epa").filter(drop).mean().alias("passing"),
        c("passer_id").filter(drop).drop_nulls().mode().sort().first().alias("qb"),
    ).collect()


def load(through, *, opening_week=False):
    stats, games = {}, []
    for year in range(FIRST, through + 1):
        kinds = ("schedules",) if opening_week and year == through else ("pbp", "schedules")
        for kind in kinds:
            if not nflverse._cache_path(kind, year).exists():
                raise FileNotFoundError(f"Missing {kind} for {year}. Run backfill for this season.")
        if "pbp" in kinds:
            frame = aggregate(pl.scan_parquet(nflverse._cache_path("pbp", year)))
            for gid, team, *values, qb in frame.iter_rows():
                rates = np.array([x if x is not None else avg for x, avg in zip(values, PRIOR)])
                stats[gid, RELOCATED.get(team, team)] = (rates, qb)
        schedule = pl.read_parquet(nflverse._cache_path("schedules", year))
        for game in schedule.filter(pl.col("game_type") == "REG").iter_rows(named=True):
            for key in ("home_team", "away_team"):
                game[key] = RELOCATED.get(game[key], game[key])
            games.append(game)
    return sorted(games, key=itemgetter("season", "week", "game_id")), stats


def _weather_key(g):
    return g["stadium_id"], int(str(g["gameday"])[5:7])


class State:
    def __init__(self):
        self.off = defaultdict(lambda: PRIOR.copy())
        self.defense = defaultdict(lambda: PRIOR.copy())
        self.passers = {}
        self.qb_epa = defaultdict(float)
        self.climate = defaultdict(lambda: np.array([0., 0., 3.]))

    def offseason(self):
        for table in (self.off, self.defense):
            for team in table:
                table[team] = PRIOR + .55 * (table[team] - PRIOR)
        for qb in self.qb_epa:
            self.qb_epa[qb] *= .7

    def update(self, g, stats):
        h, a = g["home_team"], g["away_team"]
        for team, opp in ((h, a), (a, h)):
            rates, qb = stats[g["game_id"], team]
            off, defense = self.off[team], self.defense[opp]
            # Discount the opponent's estimated contribution before updating.
            adjusted = rates.copy()
            allowed = rates.copy()
            adjusted[0] -= .65 * defense[0]
            allowed[0] -= .65 * off[0]
            self.off[team] = .86 * off + .14 * adjusted
            self.defense[opp] = .86 * defense + .14 * allowed
            if qb:
                self.passers[team] = qb
                self.qb_epa[qb] = .88 * self.qb_epa[qb] + .12 * rates[-1]
        # Historical climate proxy, with indoor games contributing no wind/cold.
        cold = max(0, 50 - (g["temp"] if g["temp"] is not None else 65))
        self.climate[_weather_key(g)] += [cold, g["wind"] or 0, 1]

    def features(self, g):
        h, a = g["home_team"], g["away_team"]
        neutral = g["location"] == "Neutral"
        site = stadiums.venue(g["stadium_id"], h, stadium=g["stadium"], neutral=neutral)

        def side(team, rest):
            origin = stadiums.home_venue(team)
            miles = stadiums.haversine_miles(origin, site) if origin and site else 0
            return np.r_[self.off[team], self.defense[team], self.qb_epa[self.passers.get(team)],
                         min(rest or 7, 14), miles]

        home, away = side(h, g["home_rest"]), side(a, g["away_rest"])
        cold, wind, n = self.climate[_weather_key(g)]
        # Symmetry: swapping teams flips neutral margin and preserves total.
        margin = np.r_[home - away, float(not neutral)]
        total = np.r_[home + away, cold / n, wind / n, float(neutral)]
        return margin, total


def examples(games, stats):
    state = State()
    season = None
    for (year, _), group in groupby(games, key=itemgetter("season", "week")):
        if year != season:
            state.offseason()
            season = year
        week = list(group)
        for g in week:
            if year > FIRST:
                yield g, state.features(g)
        for g in week:
            if None not in (g["home_score"], g["away_score"]):
                state.update(g, stats)


def regress(x, y, intercept):
    x, y = np.asarray(x), np.asarray(y)
    center = x.mean(axis=0) if intercept else np.zeros(x.shape[1])
    scale = x.std(axis=0) if intercept else np.sqrt((x ** 2).mean(axis=0))
    scale[scale < 1e-8] = 1
    z = (x - center) / scale
    base = y.mean() if intercept else 0.
    weights = np.linalg.solve(z.T @ z + PENALTY * np.eye(z.shape[1]), z.T @ (y - base)) / scale
    return weights, base - center @ weights


def train(rows):
    x, z, margins, totals = [], [], [], []
    for g, (mx, tx) in rows:
        h, a = g["home_score"], g["away_score"]
        if None not in (h, a):
            x.append(mx)
            z.append(tx)
            margins.append(h - a)
            totals.append(h + a)
    return (regress(x, margins, False), regress(z, totals, True)), len(x)


def predict(model, features):
    result = tuple(round(float(x @ w + b), 4) for (w, b), x in zip(model, features))
    if not np.isfinite(result).all():
        raise ValueError("Non-finite efficiency forecast")
    return result


def holdout():
    rows = list(examples(*load(END)))
    model, n = train([row for row in rows if row[0]["season"] < TEST])
    results = []
    for g, features in rows:
        if g["season"] < TEST or None in (g["home_score"], g["away_score"],
                                         g["spread_line"], g["total_line"]):
            continue
        results.append((g, {"Market": (g["spread_line"], g["total_line"]),
                            "Efficiency": predict(model, features)}))
    # Closing line is the historical reference, so CLV is undefined.
    def score(sample):
        metrics = {}
        for name in ("Market", "Efficiency"):
            metric = benchmark._metrics(sample, name)
            metric.update(clv=None, clv_n=0)
            metrics[name] = metric
        return dict(games=len(sample), models=metrics)

    return dict(recipe=RECIPE, training_games=n, **score(results),
                seasons={str(y): score([r for r in results if r[0]["season"] == y])
                         for y in range(TEST, END + 1)})


def capture(conn, season):
    """Freeze available pregame projections, retrying missing prior-week data."""
    now = datetime.now(benchmark.ET)
    monday = now.date() + timedelta(days=(-now.weekday()) % 7)
    targets = {}
    for r in conn.execute("""
        SELECT * FROM games g WHERE season=? AND game_type='REG'
        AND gameday BETWEEN ? AND ? AND home_score IS NULL AND away_score IS NULL
        AND gametime IS NOT NULL AND spread_line IS NOT NULL AND total_line IS NOT NULL
        AND NOT EXISTS (SELECT 1 FROM weekly_forecasts w WHERE w.game_id=g.game_id AND w.recipe=?)
    """, (season, now.date().isoformat(), monday.isoformat(), RECIPE)):
        kickoff = datetime.fromisoformat(f"{r['gameday']}T{r['gametime']}").replace(tzinfo=benchmark.ET)
        if kickoff > now:
            targets[r["game_id"]] = (r, kickoff)
    if not targets:
        return 0

    last_week = max(r["week"] for r, _ in targets.values())
    if last_week > 1:
        # Reuse a recent cache, but retry if a Monday result hasn't landed yet.
        nflverse.pbp([season])
    games, stats = load(season, opening_week=last_week == 1)
    games = [g for g in games if g["season"] < season or g["week"] <= last_week]
    prior = [g for g in games if g["season"] == season and g["week"] < last_week]
    if any(None in (g["home_score"], g["away_score"]) for g in prior):
        raise RuntimeError("Previous week still awaiting final scores")
    missing = [g["game_id"] for g in prior if g["week"] < last_week
               and g["home_score"] is not None
               and any((g["game_id"], g[k]) not in stats for k in ("home_team", "away_team"))]
    if missing:
        nflverse.pbp([season], refresh=True)
        _, stats = load(season)
    training, future = [], {}
    for game, x in examples(games, stats):
        if game["season"] < season:
            training.append((game, x))
        elif game["game_id"] in targets:
            future[game["game_id"]] = x
            if len(future) == len(targets):
                break
    if future.keys() != targets.keys():
        raise RuntimeError("Schedule cache missing one or more forecast games")
    model, n = train(training)
    added = 0
    for gid, features in future.items():
        game, kickoff = targets[gid]
        margin, total = predict(model, features)
        stamp = datetime.now(timezone.utc)
        if stamp >= kickoff:
            continue
        added += conn.execute("""
            INSERT INTO weekly_forecasts
            (game_id,recipe,captured_at,training_games,market_margin,market_total,margin,total)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING
        """, (gid, RECIPE, stamp.isoformat(), n, game["spread_line"], game["total_line"],
              margin, total)).rowcount
    return added
