"""Push a read-only mirror of the database to Firestore.

SQLite remains the source of truth: the scheduled jobs write there, backtests
read there, and nothing in the bot depends on this module succeeding. If
Firebase credentials are absent or the network is down, the sync no-ops and the
bot carries on.

The mirror is deliberately denormalised -- one document per game carrying the
game, its current prediction and its result -- so the dashboard renders a week
from a single query rather than joining on the client.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from . import benchmark, calibration, config, evidence, no_injury, track, version

# Written for the dashboard to consume in development, when there is no
# Firebase project to point at yet. The Next.js app is the repository root and
# the Python project lives in bot/, so this reaches one level up into public/.
SNAPSHOT_DIR = config.ROOT.parent / "public" / "data"

COLLECTION = "games"
META_COLLECTION = "meta"


def _credentials_path() -> Path | None:
    raw = os.getenv("FIREBASE_CREDENTIALS")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = config.ROOT / path
    return path if path.exists() else None


def available() -> bool:
    return _credentials_path() is not None


def _client():
    """Lazily build a Firestore client. Returns None when unconfigured."""
    creds = _credentials_path()
    if creds is None:
        return None
    try:
        import firebase_admin
        from firebase_admin import credentials as fb_credentials
        from firebase_admin import firestore
    except ImportError:
        return None

    if not firebase_admin._apps:
        firebase_admin.initialize_app(fb_credentials.Certificate(str(creds)))
    return firestore.client()


def _game_documents(conn, season: int, week: int | None) -> list[dict]:
    """One document per game: schedule, current prediction, result if graded."""
    from . import consensus, sol
    sol_docs = sol.documents(conn, season)
    panels = consensus.panels(conn, season)
    sql = """
        SELECT g.game_id, g.season, g.week, g.game_type, g.gameday, g.weekday,
               g.gametime, g.home_team, g.away_team, g.home_score, g.away_score,
               g.spread_line, g.total_line, g.home_moneyline, g.away_moneyline, g.stadium, g.roof, g.referee,
               g.div_game, g.home_coach, g.away_coach,
               p.id AS prediction_id, p.model, p.created_at, p.run_label, p.predictor_version,
               p.pick_type, p.pick_side, p.conviction, p.line_at_pick,
               p.price_at_pick, p.confidence, p.projected_margin,
               p.projected_total, p.headline, p.paragraph, p.key_factors,
               p.decision_table, p.timing,
               f.data_gaps, f.payload,
               r.pick_result, r.profit_units, r.clv_points,
               r.closing_line, r.closing_total,
               pm.verdict, pm.explanation, pm.lesson, pm.miss,
               rf.reasons AS recheck_reasons, rf.checked_at AS recheck_at
        FROM games g
        LEFT JOIN predictions p
               ON p.game_id = g.game_id AND p.superseded_by IS NULL
              AND p.run_label != 'backtest'
        LEFT JOIN features f ON f.id = p.features_id
        LEFT JOIN results r ON r.prediction_id = p.id
        LEFT JOIN post_mortems pm ON pm.prediction_id = p.id
        LEFT JOIN recheck_flags rf ON rf.game_id = g.game_id
              AND rf.prediction_id IS p.id
        WHERE g.season = ?
    """
    params: list = [season]
    if week is not None:
        sql += " AND g.week = ?"
        params.append(week)
    sql += " ORDER BY g.week, g.gameday, g.gametime"

    docs = []
    for row in conn.execute(sql, params).fetchall():
        r = dict(row)
        doc = {
            "game_id": r["game_id"],
            "season": r["season"],
            "week": r["week"],
            "game_type": r["game_type"],
            "gameday": r["gameday"],
            "weekday": r["weekday"],
            "gametime_et": r["gametime"],
            "home_team": r["home_team"],
            "away_team": r["away_team"],
            "stadium": r["stadium"],
            "roof": r["roof"],
            "referee": r["referee"],
            "divisional": bool(r["div_game"]),
            "home_coach": r["home_coach"],
            "away_coach": r["away_coach"],
            "closing_spread_home": r["spread_line"],
            "closing_total": r["total_line"],
            "home_moneyline": r["home_moneyline"],
            "away_moneyline": r["away_moneyline"],
            "final": (
                {"home": r["home_score"], "away": r["away_score"]}
                if r["home_score"] is not None
                else None
            ),
            "prediction": None,
            "result": None,
        }
        # Lift the inputs the pick was argued from out of the stored feature
        # pack. The full pack is tens of kilobytes of raw inputs, so this is a
        # slice -- but a wide enough one that the page can show every factor
        # that moved the number rather than only the ones the write-up chose to
        # name. Prose cites two departures rhetorically; the table shows all of
        # them, for both teams, which is what you need to check the reasoning.
        if r.get("payload"):
            try:
                pack = json.loads(r["payload"])
                units = (pack.get("matchup") or {}).get("unit_ratings")
                if units:
                    doc["unit_ratings"] = units
                h2h = (pack.get("matchup") or {}).get("head_to_head")
                if h2h and h2h.get("meetings"):
                    doc["head_to_head"] = h2h

                factors: dict = {}
                wx = pack.get("weather")
                if wx:
                    factors["weather"] = wx
                sit = pack.get("situation")
                if sit:
                    factors["situation"] = sit
                for side in ("home", "away"):
                    blk = pack.get(side) or {}
                    picked = {
                        k: blk[k]
                        for k in ("roster_turnover", "prior_season_record", "injuries")
                        if blk.get(k) is not None
                    }
                    if picked:
                        factors[side] = picked
                if factors:
                    doc["factors"] = factors
            except (ValueError, TypeError):
                pass

        if r["prediction_id"] is not None:
            doc["prediction"] = {
                "id": r["prediction_id"],
                "model": r["model"],
                "version": version.short(r["predictor_version"]),
                "calibrated": _calibrated(conn, r),
                "created_at": r["created_at"],
                "run_label": r["run_label"],
                "pick_type": r["pick_type"],
                "pick_side": r["pick_side"],
                "line_at_pick": r["line_at_pick"],
                "price_at_pick": r["price_at_pick"],
                "confidence": r["confidence"],
                "projected_margin": r["projected_margin"],
                "projected_total": r["projected_total"],
                "conviction": r["conviction"],
                "headline": r["headline"],
                "paragraph": r["paragraph"],
                "key_factors": json.loads(r["key_factors"] or "[]"),
                "decision_table": json.loads(r["decision_table"] or "[]"),
                "data_gaps": json.loads(r["data_gaps"] or "[]"),
                "edge": _pick_edge(r),
                "timing": json.loads(r["timing"]) if r["timing"] else None,
            }
        # Sol's review of the standing pick: the case against, then the side it
        # would honestly bet. Graded at the pick's own number once the pick is.
        # A pick Sol overruled carries the review of Edgelord's pick beneath it.
        if r["prediction_id"] is not None:
            reviewed_id, edgelord_side = r["prediction_id"], r["pick_side"]
            overruled = r["run_label"] == "sol"
            if overruled:
                e = conn.execute(
                    "SELECT id, pick_side FROM predictions WHERE superseded_by = ? "
                    "ORDER BY id DESC LIMIT 1", (r["prediction_id"],),
                ).fetchone()
                if e:
                    reviewed_id, edgelord_side = e["id"], e["pick_side"]
            rv = conn.execute(
                "SELECT model, created_at, review_side, confidence, weakest_point, "
                "reasoning FROM reviews WHERE prediction_id = ? ORDER BY id DESC LIMIT 1",
                (reviewed_id,),
            ).fetchone()
            if rv:
                agrees = rv["review_side"] == edgelord_side
                result = None
                if r["pick_result"] is not None:
                    # The standing pick is graded; Sol's side is it, or its opposite.
                    same = rv["review_side"] == r["pick_side"]
                    result = r["pick_result"] if same else _flipped(r["pick_result"])
                doc["review"] = {
                    "model": rv["model"],
                    "created_at": rv["created_at"],
                    "side": rv["review_side"],
                    "agrees": agrees,
                    "overruled": overruled,
                    "edgelord_side": edgelord_side,
                    "confidence": rv["confidence"],
                    "weakest_point": rv["weakest_point"],
                    "case_against": rv["reasoning"],
                    "result": result,
                }
        # The pick's inputs changed after it was made and it has not been rerun.
        # Shown on the card so a stale pick never reads as a current one.
        # A game with no pick yet is flagged too ("no pick yet"), but there is
        # no pick for the warning to be about.
        if r["recheck_reasons"] and r["prediction_id"] is not None and r["pick_result"] is None:
            doc["recheck"] = {
                "checked_at": r["recheck_at"],
                "reasons": json.loads(r["recheck_reasons"]),
            }
        if r["pick_result"] is not None:
            doc["result"] = {
                "pick_result": r["pick_result"],
                "profit_units": r["profit_units"],
                "clv_points": r["clv_points"],
                "closing_line": r["closing_line"],
                "closing_total": r["closing_total"],
            }
        # Losses travel with their explanation. A record that shows the misses
        # but not why they happened is the same missing caveat problem as a win
        # rate with no sample size beside it.
        if r["miss"] is not None:
            try:
                miss = json.loads(r["miss"])
            except (ValueError, TypeError):
                miss = {}
            doc["post_mortem"] = {
                "verdict": r["verdict"],
                "explanation": r["explanation"],
                "lesson": r["lesson"],
                "miss": miss,
            }
        if r["pick_type"] == "spread":
            doc["line_history"] = _history(conn, r)
        if r["game_id"] in panels:
            doc["consensus"] = panels[r["game_id"]]
        if r["game_id"] in sol_docs:
            doc["sol_v1"] = sol_docs[r["game_id"]]
        docs.append(doc)
    return docs


def _history(conn, r):
    """One source throughout, before kickoff only, in home-margin notation."""
    if not r["gametime"]:
        return []
    kickoff = datetime.fromisoformat(f"{r['gameday']}T{r['gametime']}").replace(tzinfo=benchmark.ET)
    history = []
    for row in conn.execute("""
        SELECT captured_at, spread_home FROM line_snapshots
        WHERE game_id=? AND book='nflverse' AND spread_home IS NOT NULL
        ORDER BY captured_at
    """, (r["game_id"],)):
        when = datetime.fromisoformat(row["captured_at"])
        if when.tzinfo and when < kickoff and (not history or history[-1]["line"] != row["spread_home"]):
            history.append({"at": row["captured_at"], "line": row["spread_home"]})
    return history


def _calibrated(conn, r):
    """Historical hit rate for this recipe, market and raw confidence band."""
    if not r["predictor_version"] or r["confidence"] is None or r["pick_type"] == "pass":
        return None
    n, wins = conn.execute("""
        SELECT count(*), sum(t.pick_result='win') FROM results t
        JOIN predictions p ON p.id=t.prediction_id JOIN games g ON g.game_id=p.game_id
        WHERE p.predictor_version=? AND p.pick_type=? AND p.superseded_by IS NULL
        AND p.run_label!='backtest' AND t.pick_result IN ('win','loss')
        AND t.graded_at < ? AND g.gameday < ? AND p.confidence / 5 = ?
    """, (r["predictor_version"], r["pick_type"], r["created_at"], r["gameday"],
          r["confidence"] // 5)).fetchone()
    if n < 50:
        return None
    lo, hi = evidence.wilson_interval(wins, n)
    return dict(n=n, pct=round(100*wins/n), low=round(100*lo), high=round(100*hi))


def _flipped(result: str) -> str:
    """The other side's result at the same number."""
    return {"win": "loss", "loss": "win"}.get(result, result)


def _pick_edge(r: dict) -> float | None:
    """Points the projection beat the line by, toward the picked side.

    Measured against the number in the pack the pick was built from -- the one
    the model actually saw -- so it is the edge it claimed, not one recomputed
    against a line that moved afterwards. At or under a point it is a coin flip.
    """
    try:
        market = json.loads(r["payload"] or "{}").get("market") or {}
    except (ValueError, TypeError):
        return None
    if r["pick_type"] == "spread":
        line = market.get("current_spread_home")
        if line is None or r["projected_margin"] is None:
            return None
        move = r["projected_margin"] - line
        return round(move if r["pick_side"] == r["home_team"] else -move, 2)
    if r["pick_type"] == "total":
        line = market.get("current_total")
        if line is None or r["projected_total"] is None:
            return None
        diff = r["projected_total"] - line
        return round(diff if r["pick_side"] == "over" else -diff, 2)
    return None


def _clv_series(conn, season: int) -> list[dict]:
    """Per-week CLV and units, for the trend chart."""
    rows = conn.execute(
        "SELECT g.week, AVG(r.clv_points) clv, SUM(r.profit_units) units, "
        "COUNT(*) n FROM results r "
        "JOIN predictions p ON p.id = r.prediction_id "
        "JOIN games g ON g.game_id = r.game_id "
        "WHERE g.season = ? AND p.superseded_by IS NULL AND p.pick_type != 'pass' "
        "AND p.run_label != 'backtest' "
        "GROUP BY g.week ORDER BY g.week",
        (season,),
    ).fetchall()
    return [
        {
            "week": r["week"],
            "avg_clv": round(r["clv"], 3) if r["clv"] is not None else None,
            "units": round(r["units"] or 0, 2),
            "plays": r["n"],
        }
        for r in rows
    ]


def build_payload(conn, season: int, *, week: int | None = None) -> dict:
    from .models import advanced
    evaluation = conn.execute("SELECT report FROM model_evaluations WHERE recipe=?",
                              (advanced.RECIPE,)).fetchone()
    return {
        "season": season,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "benchmark": {**benchmark.report(conn, season),
                      "weekly": benchmark.weekly_report(conn, season),
                      "efficiency": benchmark.weekly_report(conn, season, recipe=advanced.RECIPE),
                      "holdout": json.loads(evaluation["report"]) if evaluation else None,
                      "historical": benchmark.report(conn, season, replay=True)},
        "coin_trial": track.coin_flip_shadow(conn) if season == track.COIN_FLIP_SHADOW_SEASON else None,
        "games": _game_documents(conn, season, week),
        "record": track.record(conn, season=season),
        "weekly": _clv_series(conn, season),
        # How much the record itself should be believed -- shipped alongside
        # it so the dashboard can never show a hot streak without the caveat.
        "evidence": evidence.assess(conn, season=season),
        # What the blind predictor has learned about its own factor points --
        # the one place results feed back, so it is shown, never hidden.
        "calibration": calibration.current(conn),
        # The blind picks replayed with injury points at zero, graded beside
        # the real ones. Display only: nothing here changes a pick.
        "no_injury": no_injury.compare(conn, season),
        "synthetic": False,
    }


def write_snapshot(payload: dict, *, name: str | None = None) -> Path:
    """Local JSON the dashboard falls back to when Firestore is unconfigured."""
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    path = SNAPSHOT_DIR / (name or f"season-{payload['season']}.json")
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")

    index = SNAPSHOT_DIR / "index.json"
    seasons = sorted(
        {int(p.stem.split("-")[1]) for p in SNAPSHOT_DIR.glob("season-*.json")}
    )
    index.write_text(
        json.dumps({"seasons": seasons, "latest": seasons[-1] if seasons else None}, indent=1),
        encoding="utf-8",
    )
    return path


def _live_week(conn, season: int) -> int | None:
    """The week currently in play, by the same rule as `run_task.ps1`.

    Mirrored even when it holds no picks so that typing `/week/N` for the live
    slate shows an honest "not picked yet" rather than a 404, which would read
    as the season being over.

    The homepage no longer depends on this. It used to open on the live week,
    which is why the exception was added; it now opens on the newest week that
    actually has picks, so nothing links here until a prediction run happens.
    Kept because direct URLs and bookmarks still reach it, at a cost of at most
    16 documents.
    """
    row = conn.execute(
        'SELECT week FROM games WHERE season = ? AND gameday >= date("now", "-2 day") '
        "ORDER BY gameday, gametime LIMIT 1",
        (season,),
    ).fetchone()
    return row["week"] if row else None


def push(conn, season: int, *, week: int | None = None, snapshot: bool = True) -> dict:
    """Mirror to Firestore and optionally write the local snapshot."""
    payload = build_payload(conn, season, week=None if snapshot else week)
    out = {
        "season": season,
        "games": len(payload["games"]),
        "predictions": sum(1 for g in payload["games"] if g["prediction"]),
        "firestore": "skipped",
        "snapshot": None,
    }

    if snapshot:
        out["snapshot"] = str(write_snapshot(payload))
        if week is not None:
            payload["games"] = [g for g in payload["games"] if g["week"] == week]
            out["games"] = len(payload["games"])
            out["predictions"] = sum(bool(g["prediction"]) for g in payload["games"])

    # Computed from final scores, no model call. A failure here must not stop
    # the picks reaching the dashboard, so it is reported rather than raised.
    rating_doc = None
    try:
        from . import ratings

        rating_doc = ratings.payload(season)
        path = SNAPSHOT_DIR / f"ratings-{season}.json"
        SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rating_doc, indent=1), encoding="utf-8")
        out["ratings"] = f"week {rating_doc['week']}, {path}"
    except Exception as e:  # noqa: BLE001
        out["ratings"] = f"failed: {e}"

    client = _client()
    if client is None:
        out["firestore"] = (
            "no credentials (set FIREBASE_CREDENTIALS to a service account json)"
        )
        return out

    live = _live_week(conn, season)
    batch = client.batch()
    written = 0
    for doc in payload["games"]:
        # Only mirror games we have something to say about; the full schedule
        # would be thousands of pointless documents. The live week is the
        # exception -- see `_live_week`.
        if (
            doc["prediction"] is None
            and "consensus" not in doc
            and doc["final"] is None
            and doc["week"] != live
        ):
            continue
        batch.set(client.collection(COLLECTION).document(doc["game_id"]), doc)
        written += 1
        if written % 400 == 0:  # Firestore caps a batch at 500 operations.
            batch.commit()
            batch = client.batch()

    batch.set(
        client.collection(META_COLLECTION).document(f"record-{season}"),
        {
            "season": season,
            "generated_at": payload["generated_at"],
            "record": payload["record"],
            "benchmark": payload["benchmark"],
            "coin_trial": payload["coin_trial"],
            "weekly": payload["weekly"],
            # Must travel with the record. Without it the deployed dashboard
            # shows a win rate and no verdict, which is the one combination
            # this project is trying to avoid.
            "evidence": payload["evidence"],
            "calibration": payload["calibration"],
            "no_injury": payload["no_injury"],
        },
    )
    if rating_doc is not None:
        batch.set(
            client.collection(META_COLLECTION).document(f"ratings-{season}"),
            rating_doc,
        )
    batch.commit()

    out["firestore"] = (
        f"wrote {written} game docs + record-{season}"
        + (f" + ratings-{season}" if rating_doc is not None else "")
    )
    return out
