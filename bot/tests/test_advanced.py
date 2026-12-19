from datetime import datetime

import numpy as np
import polars as pl
import pytest

from edgelord import benchmark, cli, config, db, sync, track
from edgelord.models import advanced as model
from edgelord.sources import nflverse


def game(gid, season, week):
    return dict(game_id=gid, season=season, week=week, gameday=f"{season}-09-15",
                home_team="BUF", away_team="MIA", home_rest=7, away_rest=7,
                stadium_id="BUF00", stadium=None, location="Home", home_score=28,
                away_score=21, temp=32, wind=15, spread_line=4, total_line=44)


def stats(games):
    return {(g["game_id"], t): (model.PRIOR + offset, t + "-passer")
            for g in games for t, offset in [("BUF", .1), ("MIA", -.1)]}


def test_week_is_frozen_before_scores_weather_and_passer_are_seen():
    games = [game("past", 2016, 17), game("earlier", 2017, 1), game("target", 2017, 1),
             game("later", 2017, 2)]
    plays = stats(games)
    before = list(model.examples(games, plays))
    games[2].update(temp=95, wind=0, home_score=72, spread_line=-15, total_line=60,
                    home_qb_id="unknown")
    plays["earlier", "BUF"] = (model.PRIOR + 3, "new")
    plays["target", "MIA"] = (model.PRIOR - 1, "backup")
    after = list(model.examples(games, plays))
    for x, y in zip(before[1][1], after[1][1]):
        np.testing.assert_array_equal(x, y)
    assert not np.array_equal(before[2][1][0], after[2][1][0])
    assert not np.array_equal(before[2][1][1], after[2][1][1])


def test_play_aggregation_excludes_spikes_kneels_and_postseason():
    base = dict(game_id="g", season_type="REG", posteam="BUF", qb_dropback=1, rush=0,
                passer_id="qb", qb_kneel=0, qb_spike=0, yards_gained=22, epa=1.,
                success=1, sack=0, qb_hit=0)
    plays = [base, dict(base, rush=1, qb_dropback=0, yards_gained=-1, epa=-.5),
             dict(base, qb_spike=1), dict(base, qb_kneel=1), dict(base, season_type="POST")]
    r = model.aggregate(pl.DataFrame(plays).lazy()).row(0, named=True)
    assert r["epa"] == .25 and r["explosive"] == .5
    assert r["stuff"] == 1 and r["passing"] == 1 and r["qb"] == "qb"


def test_neutral_matchup_symmetry():
    g = game("g", 2017, 1)
    g.update(location="Neutral", stadium_id="ATL97", home_rest=5)
    state = model.State()
    state.update(g, stats([g]))
    x, y = state.features(g)
    rev_x, rev_y = state.features(dict(g, home_team="MIA", away_team="BUF", home_rest=7, away_rest=5))
    np.testing.assert_allclose(x, -rev_x)
    np.testing.assert_allclose(y, rev_y)


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "advanced.db")
    db.init()
    with db.session() as c:
        yield c


def test_separate_forecast_and_no_recapture(conn, monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 9, 15, 10, tzinfo=benchmark.ET).astimezone(tz)

    monkeypatch.setattr(model, "datetime", Clock)
    games = [game("train", 2017, 1), game("next", 2026, 1)]
    games[-1].update(home_score=None, away_score=None)
    monkeypatch.setattr(model, "load", lambda season, opening_week: (games, stats(games)))
    conn.execute("""INSERT INTO games(game_id,season,week,game_type,gameday,gametime,
                  home_team,away_team,spread_line,total_line)
                  VALUES ('next',2026,1,'REG','2026-09-15','13:00','BUF','MIA',4,44)""")
    assert model.capture(conn, 2026) == 1
    conn.execute("UPDATE games SET spread_line=8")
    assert model.capture(conn, 2026) == 0
    assert not benchmark.weekly_report(conn, 2026)["pending"]
    row = benchmark.weekly_report(conn, 2026, recipe=model.RECIPE)["pending"][0]
    assert row["forecasts"]["Market"] == (4, 44)
    assert "Efficiency" in row["forecasts"]
    conn.execute("UPDATE games SET home_score=28,away_score=21")
    report = benchmark.weekly_report(conn, 2026, recipe=model.RECIPE)
    assert report["games"] == 1 and report["models"]["Market"]["margin_mae"] == 3
    assert track.record(conn, season=2026)["overall"]["plays"] == 0


def test_missing_pbp_still_publishes_other_models(conn, monkeypatch):
    import datetime as dt

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 9, 15, 10, tzinfo=tz)

    monkeypatch.setattr(dt, "datetime", Clock)
    monkeypatch.setattr(nflverse, "sync_games", lambda *a, **kw: 1)
    monkeypatch.setattr(nflverse, "snapshot_lines", lambda *a, **kw: {})
    monkeypatch.setattr(model, "capture", lambda *a: (_ for _ in ()).throw(FileNotFoundError()))
    called = []
    monkeypatch.setattr(sync, "push", lambda c, year: called.append(year) or {"firestore": "wrote 1"})
    assert cli.cmd_weekly_shadows(None) == 1
    assert called == [2026]
