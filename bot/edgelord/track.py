"""Grading and running record.

Sign convention throughout: a stored `line_at_pick` is expressed as "the team we
picked is favoured by this many points", so it is `spread_home` for a home pick
and `-spread_home` for an away pick. The picked side covers when its actual
margin exceeds that number.

Closing line value is the reason `line_at_pick` exists. Win rate over a
seventeen-week sample is mostly noise; whether the bot was consistently on the
better side of the number is not.
"""

from __future__ import annotations

from datetime import datetime

# Books price standard sides at -110 unless we captured something better.
DEFAULT_PRICE = -110


def payout(price: int | None) -> float:
    """Profit on a one-unit win at American odds."""
    price = price if price is not None else DEFAULT_PRICE
    return price / 100.0 if price > 0 else 100.0 / abs(price)


def effective_line(pick_type: str, pick_side: str, home: str, line_at_pick: float | None,
                   spread_line: float | None, total_line: float | None) -> float | None:
    """The number a pick is actually graded against.

    `line_at_pick` is what was available when we picked; with no snapshot we
    fall back to the nflverse closing number. Grading and the post-mortem have
    to agree on this or they are describing two different bets.
    """
    if line_at_pick is not None:
        return line_at_pick
    if pick_type == "spread":
        if spread_line is None:
            return None
        return spread_line if pick_side == home else -spread_line
    if pick_type == "total":
        return total_line
    return None


def _spread_grade(pick_side: str, home: str, line: float, home_score: int, away_score: int):
    margin = (home_score - away_score) if pick_side == home else (away_score - home_score)
    if margin > line:
        return "win"
    if margin < line:
        return "loss"
    return "push"


def _total_grade(pick_side: str, line: float, home_score: int, away_score: int):
    total = home_score + away_score
    if total == line:
        return "push"
    if pick_side == "over":
        return "win" if total > line else "loss"
    return "win" if total < line else "loss"


def _clv(pick_type: str, pick_side: str, home: str, line: float | None,
         closing_spread: float | None, closing_total: float | None) -> float | None:
    """Positive means we held a better number than the market closed at."""
    if line is None:
        return None
    if pick_type == "spread":
        if closing_spread is None:
            return None
        close = closing_spread if pick_side == home else -closing_spread
        # Lower is better for the side we backed, so beating the close means
        # our number was below where it settled.
        return round(close - line, 2)
    if pick_type == "total":
        if closing_total is None:
            return None
        return round(
            (closing_total - line) if pick_side == "over" else (line - closing_total), 2
        )
    return None


def grade(conn, *, regrade: bool = False) -> int:
    """Grade every prediction whose game has finished. Returns rows written."""
    where = "" if regrade else "AND r.prediction_id IS NULL"
    rows = conn.execute(
        f"""
        SELECT p.id, p.game_id, p.pick_type, p.pick_side, p.line_at_pick,
               p.price_at_pick, g.home_team, g.home_score, g.away_score,
               g.spread_line, g.total_line
        FROM predictions p
        JOIN games g ON g.game_id = p.game_id
        LEFT JOIN results r ON r.prediction_id = p.id
        WHERE g.home_score IS NOT NULL {where}
        """
    ).fetchall()

    written = 0
    for r in rows:
        pick_type, side, line = r["pick_type"], r["pick_side"], r["line_at_pick"]
        home, hs, as_ = r["home_team"], r["home_score"], r["away_score"]

        line = effective_line(
            pick_type, side, home, line, r["spread_line"], r["total_line"]
        )

        if pick_type == "pass" or line is None:
            outcome, profit = "push", 0.0
        elif pick_type == "spread":
            outcome = _spread_grade(side, home, line, hs, as_)
            profit = payout(r["price_at_pick"]) if outcome == "win" else (
                -1.0 if outcome == "loss" else 0.0
            )
        else:
            outcome = _total_grade(side, line, hs, as_)
            profit = payout(r["price_at_pick"]) if outcome == "win" else (
                -1.0 if outcome == "loss" else 0.0
            )

        conn.execute(
            "INSERT OR REPLACE INTO results (prediction_id, game_id, home_score, "
            "away_score, closing_line, closing_total, pick_result, profit_units, "
            "clv_points, graded_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                r["id"], r["game_id"], hs, as_, r["spread_line"], r["total_line"],
                outcome, round(profit, 4),
                _clv(pick_type, side, home, r["line_at_pick"],
                     r["spread_line"], r["total_line"]),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        written += 1
    return written


def _summarise(rows: list) -> dict:
    graded = [r for r in rows if r["pick_type"] != "pass"]
    wins = sum(r["pick_result"] == "win" for r in graded)
    losses = sum(r["pick_result"] == "loss" for r in graded)
    pushes = sum(r["pick_result"] == "push" for r in graded)
    profit = sum(r["profit_units"] or 0 for r in graded)
    clvs = [r["clv_points"] for r in graded if r["clv_points"] is not None]
    decided = wins + losses
    staked = wins + losses  # one unit risked per decided play

    return {
        "plays": len(graded),
        "passes": len(rows) - len(graded),
        "record": f"{wins}-{losses}" + (f"-{pushes}" if pushes else ""),
        "win_pct": round(wins / decided, 3) if decided else None,
        "units": round(profit, 2),
        "roi": round(profit / staked, 3) if staked else None,
        "avg_clv": round(sum(clvs) / len(clvs), 2) if clvs else None,
        "clv_positive_pct": (
            round(sum(c > 0 for c in clvs) / len(clvs), 3) if clvs else None
        ),
    }


COIN_FLIP_SHADOW_SEASON = 2026
COIN_FLIP_SHADOW_START_WEEK = 14
# The standing picks the trial reads: blind-v9, and from Week 14 blind-v10 and
# blind-v11 (split picks capped at coin_flip, so passing on coin flips also
# passes on every split from then; v11 changes only the writing).
COIN_FLIP_SHADOW_BASELINES = ("blind-v9+31b432a177", "blind-v10+1ce3b48fab",
                              "blind-v11+a483be8ac6")


def coin_flip_shadow(conn, *, week: int | None = None) -> dict:
    """Compare standing blind-v9/v10 picks with a policy that passes on coin flips."""
    versions = " OR ".join(
        "p.predictor_version = ? OR p.predictor_version LIKE ?"
        for _ in COIN_FLIP_SHADOW_BASELINES)
    rows = conn.execute(
        f"""
        SELECT p.pick_type, p.conviction, r.pick_result, r.profit_units, r.clv_points
        FROM predictions p JOIN games g ON g.game_id = p.game_id
        LEFT JOIN results r ON r.prediction_id = p.id
        WHERE g.season = ? AND g.week >= ? AND (? IS NULL OR g.week = ?)
          AND p.run_label = 'blind' AND p.superseded_by IS NULL
          AND ({versions})
        """,
        (COIN_FLIP_SHADOW_SEASON, COIN_FLIP_SHADOW_START_WEEK, week, week,
         *(v for b in COIN_FLIP_SHADOW_BASELINES for v in (b, f"{b} %"))),
    ).fetchall()
    graded = [row for row in rows if row["pick_result"] is not None]
    kept = [row for row in rows if row["conviction"] != "coin_flip"]
    kept_graded = [row for row in kept if row["pick_result"] is not None]
    return {
        "baseline": {**_summarise(graded), "pending": len(rows) - len(graded)},
        "shadow": {
            **_summarise(kept_graded),
            "passes": len(rows) - len(kept),
            "pending": len(kept) - len(kept_graded),
        },
    }


def by_slot(conn, *, season: int | None = None) -> dict:
    """The early picks and the gameday calls, each as its own record.

    Covers games picked since the two slots began (2026 Week 11). The gameday
    row is the official pick for those games: the gameday call, or the early
    pick where none was made. The early row is what was picked early in the
    week, whether or not a gameday call later replaced it. The gap between
    the two is what the wait until gameday was worth.
    """
    base = (
        "SELECT p.pick_type, p.pick_side, p.confidence, p.conviction, "
        "r.pick_result, r.profit_units, r.clv_points "
        "FROM results r JOIN predictions p ON p.id = r.prediction_id "
        "JOIN games g ON g.game_id = r.game_id "
        "WHERE p.run_label != 'backtest' AND p.slot IS NOT NULL"
    )
    params: tuple = ()
    if season is not None:
        base += " AND g.season = ?"
        params = (season,)
    early = conn.execute(base + " AND p.slot = 'early'", params).fetchall()
    final = conn.execute(base + " AND p.superseded_by IS NULL", params).fetchall()
    if not early and not final:
        return {}
    return {"early": _summarise(early), "gameday": _summarise(final)}


def record(conn, *, season: int | None = None) -> dict:
    """Running performance, overall and sliced by market and confidence."""
    # Backtests are excluded for the same reason they never supersede a live
    # pick: they are predictions made about games that had already finished, so
    # counting them would let a favourable replay inflate a record that is
    # supposed to describe money at risk. The pending count below already
    # filtered them; this clause is what stops them reaching the record itself.
    sql = (
        "SELECT p.pick_type, p.pick_side, p.confidence, p.conviction, "
        "p.predictor_version, p.id AS prediction_id, "
        "r.pick_result, r.profit_units, r.clv_points, g.season "
        "FROM results r JOIN predictions p ON p.id = r.prediction_id "
        "JOIN games g ON g.game_id = r.game_id "
        "WHERE p.superseded_by IS NULL AND p.run_label != 'backtest'"
    )
    params: tuple = ()
    if season is not None:
        sql += " AND g.season = ?"
        params = (season,)

    rows = conn.execute(sql, params).fetchall()

    # Live picks that have not been graded yet. Counted separately so a slate
    # that has been picked but not played reads as pending rather than as
    # nothing at all.
    pending_sql = (
        "SELECT COUNT(*) n FROM predictions p JOIN games g ON g.game_id = p.game_id "
        "LEFT JOIN results r ON r.prediction_id = p.id "
        "WHERE p.superseded_by IS NULL AND p.run_label != 'backtest' "
        "AND r.prediction_id IS NULL"
    )
    if season is not None:
        pending_sql += " AND g.season = ?"
    pending = conn.execute(pending_sql, params).fetchone()["n"]

    if not rows:
        # A complete zero summary, not a stub: the dashboard renders these
        # fields directly and a missing key shows as a blank cell.
        return {
            "best_bets": _summarise([]),
            "overall": {**_summarise([]), "pending": pending},
            "by_conviction": {},
            "by_market": {},
            "by_confidence": {},
            "by_version": {},
            "by_slot": {},
        }

    buckets = {"50-59": (50, 59), "60-64": (60, 64), "65-69": (65, 69), "70+": (70, 101)}

    best = [r for r in rows if r["conviction"] == "best_bet"]

    # One predictor at a time, oldest first. The overall line above runs every
    # method the season has used together; these are the only rows that
    # describe a single system.
    from . import version

    by_version: dict[str, list] = {}
    for r in sorted(rows, key=lambda r: r["prediction_id"]):
        by_version.setdefault(version.short(r["predictor_version"]), []).append(r)

    return {
        # The headline. Leans are opinions; best bets are what you would
        # actually have staked, so they get their own record rather than being
        # averaged into one number with everything else.
        "best_bets": _summarise(best),
        "overall": {**_summarise(rows), "pending": pending},
        "by_conviction": {
            k: _summarise([r for r in rows if r["conviction"] == k])
            for k in ("best_bet", "lean", "coin_flip")
            if any(r["conviction"] == k for r in rows)
        },
        "by_market": {
            m: _summarise([r for r in rows if r["pick_type"] == m])
            for m in ("spread", "total")
            if any(r["pick_type"] == m for r in rows)
        },
        "by_version": {k: _summarise(v) for k, v in by_version.items()},
        "by_slot": by_slot(conn, season=season),
        # If the model's own confidence signal is meaningful, the high buckets
        # should outperform the low ones. Often they do not.
        "by_confidence": {
            name: _summarise(
                [r for r in rows if r["confidence"] is not None and lo <= r["confidence"] <= hi]
            )
            for name, (lo, hi) in buckets.items()
            if any(
                r["confidence"] is not None and lo <= r["confidence"] <= hi for r in rows
            )
        },
    }


# The split-pick test. From blind-v10 a split pick -- the points with the side
# the projection expects to lose -- is capped at coin_flip (shadow.SPLIT_TIER_CAP).
# This grades the other way of playing those games, the projected winner at
# the same number, beside what was actually picked. Only games from the start
# week count: the blind-era splits before it are where the idea came from, so
# they cannot also be the evidence for it.
SPLIT_TEST_SEASON = 2026
SPLIT_TEST_START_WEEK = 14


def _flipped(result: str | None) -> tuple[str | None, float]:
    """The other side of a graded spread pick at the same number and -110."""
    if result == "win":
        return "loss", -1.0
    if result == "loss":
        return "win", round(payout(DEFAULT_PRICE), 4)
    return result, 0.0


def split_test(conn, *, season: int = SPLIT_TEST_SEASON,
               start_week: int = SPLIT_TEST_START_WEEK) -> dict:
    """Split picks as made, against the projected winner on the same games."""
    rows = conn.execute(
        """
        SELECT g.week, g.away_team, g.home_team, p.pick_side, p.projected_margin,
               p.conviction, r.pick_result, r.profit_units, r.clv_points
        FROM predictions p JOIN games g ON g.game_id = p.game_id
        LEFT JOIN results r ON r.prediction_id = p.id
        WHERE g.season = ? AND g.week >= ? AND p.run_label = 'blind'
          AND p.superseded_by IS NULL AND p.pick_type = 'spread'
          AND p.projected_margin IS NOT NULL AND p.projected_margin != 0
        ORDER BY g.week, p.id
        """,
        (season, start_week),
    ).fetchall()
    games, picked, flipped = [], [], []
    for r in rows:
        winner = r["home_team"] if r["projected_margin"] > 0 else r["away_team"]
        if r["pick_side"] == winner:
            continue
        alt_result, alt_units = _flipped(r["pick_result"])
        games.append({
            "week": r["week"], "game": f"{r['away_team']} @ {r['home_team']}",
            "pick": r["pick_side"], "projected_winner": winner,
            "conviction": r["conviction"],
            "result": r["pick_result"], "flipped_result": alt_result,
        })
        if r["pick_result"] is not None:
            picked.append({"pick_type": "spread", "pick_result": r["pick_result"],
                           "profit_units": r["profit_units"],
                           "clv_points": r["clv_points"]})
            flipped.append({"pick_type": "spread", "pick_result": alt_result,
                            "profit_units": alt_units, "clv_points": None})
    pending = sum(g["result"] is None for g in games)
    return {
        "since": f"{season} Week {start_week}",
        "games": games,
        "as_picked": {**_summarise(picked), "pending": pending},
        "projected_winner": {**_summarise(flipped), "pending": pending},
    }
