import json

import pytest

from edgelord import benchmark, cli, config, db, sync, track, version


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "benchmark.db")
    db.init()
    with db.session() as c:
        c.executemany("""
            INSERT INTO games(game_id,season,week,game_type,gameday,home_team,away_team,home_score,away_score)
            VALUES (?,2097,1,'REG','2097-09-01','A','B',24,20)
        """, [(str(i),) for i in range(128)])
        c.execute("""
            INSERT INTO games(game_id,season,week,game_type,gameday,gametime,home_team,away_team)
            VALUES ('target',2098,2,'REG','2098-09-15','13:00','A','B')
        """)
        c.execute("INSERT INTO features(game_id,built_at,payload) VALUES('target','2098-09-10',?)",
                  (json.dumps({"market": {"current_spread_home": 0, "current_total": 45}}),))
        c.execute("""
            INSERT INTO predictions(game_id,features_id,model,created_at,run_label,projected_margin,
                                    projected_total,paragraph,pick_type,pick_side,line_at_pick)
            VALUES ('target',1,'m','2098-09-10T12:00','blind',3,42,'text','spread','A',0)
        """)
        yield c


def test_frozen_and_isolated(conn):
    before = track.record(conn, season=2098)
    assert benchmark.capture_pending(conn, 2098) == 1
    original = benchmark.report(conn, 2098)
    conn.execute("UPDATE games SET home_score=99 WHERE season=2097")
    assert benchmark.capture_pending(conn, 2098) == 0
    assert benchmark.report(conn, 2098) == original
    assert track.record(conn, season=2098) == before
    assert original["pending"][0]["forecasts"]["Market"] == (0, 45)
    conn.execute("UPDATE games SET home_score=24,away_score=21,spread_line=2 WHERE game_id='target'")
    card = benchmark.report(conn, 2098)
    assert card["games"] == 1
    assert card["models"]["Live"]["record"] == "1-0-0"
    assert card["models"]["Live"]["clv"] == 2
    assert card["models"]["Market"]["margin_mae"] == 3
    assert conn.execute("SELECT count(*) FROM results").fetchone()[0] == 0


def test_replay_no_leakage(conn):
    conn.execute("UPDATE games SET home_score=24,away_score=21 WHERE game_id='target'")
    assert benchmark.capture(conn, 1) == 0
    initial = benchmark.report(conn, 2098, replay=True)
    assert initial["games"] == 1
    for week, day in [(2, "2098-09-09"), (1, "2098-09-11")]:
        conn.execute("""
            INSERT INTO games(game_id,season,week,game_type,gameday,home_team,away_team,home_score,away_score)
            VALUES (?,2098,?,'REG',?,'A','B',100,0)
        """, (day, week, day))
    assert benchmark.report(conn, 2098, replay=True) == initial
    assert conn.execute("SELECT count(*) FROM benchmark_forecasts").fetchone()[0] == 0
    conn.execute("UPDATE predictions SET created_at='2098-09-15T13:00:01'")
    assert benchmark.report(conn, 2098, replay=True)["games"] == 0


@pytest.mark.parametrize("change", ["run_label='backtest'", "superseded_by=1"])
def test_ineligible(conn, change):
    conn.execute("UPDATE predictions SET " + change)
    assert benchmark.capture(conn, 1) == 0


def test_kickoff_and_missing_market(conn):
    assert cli._pregame(conn, "target")
    conn.execute("UPDATE features SET payload='{}'")
    assert benchmark.capture(conn, 1) == 0
    conn.execute("UPDATE games SET gameday='2000-01-01' WHERE game_id='target'")
    assert not cli._pregame(conn, "target")
    assert version.fingerprint() == version.PRODUCTION_FINGERPRINT


def test_rerun_uses_only_new_pair(conn):
    assert benchmark.capture(conn, 1) == 1
    conn.execute("""
        INSERT INTO predictions(game_id,features_id,model,created_at,run_label,projected_margin,
                                projected_total,paragraph,pick_type,pick_side,line_at_pick)
        VALUES ('target',1,'m','2098-09-11T12:00','blind',-4,41,'text','spread','B',0)
    """)
    conn.execute("UPDATE predictions SET superseded_by=2 WHERE id=1")
    assert benchmark.capture(conn, 2) == 1
    assert conn.execute("SELECT count(*) FROM benchmark_forecasts").fetchone()[0] == 2
    pending = benchmark.report(conn, 2098)["pending"]
    assert len(pending) == 1 and pending[0]["forecasts"]["Live"] == (-4, 41)


def test_away_edge_and_push():
    row = {"home_score": 24, "away_score": 23, "spread_line": 1}
    forecasts = {"Market": (3, 44), "Ridge": (1, 47)}
    m = benchmark._metrics([(row, forecasts)], "Ridge")
    assert m["record"] == "1-0-0" and m["clv"] == 2
    row["home_score"] = 26
    m = benchmark._metrics([(row, forecasts)], "Ridge")
    assert m["record"] == "0-0-1" and m["roi"] is None


def test_weekly_without_live_pick(conn, monkeypatch):
    from datetime import datetime

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2098, 9, 15, 8, tzinfo=benchmark.ET).astimezone(tz)

    monkeypatch.setattr(benchmark, "datetime", Clock)
    conn.execute("DELETE FROM predictions")
    conn.execute("UPDATE games SET spread_line=0 WHERE game_id='target'")
    assert benchmark.capture_week(conn, 2098) == 0
    conn.execute("UPDATE games SET total_line=44 WHERE game_id='target'")
    assert benchmark.capture_week(conn, 2098) == 1
    conn.execute("UPDATE games SET spread_line=3 WHERE game_id='target'")
    assert benchmark.capture_week(conn, 2098) == 0
    pending = benchmark.weekly_report(conn, 2098)["pending"]
    assert pending[0]["forecasts"]["Market"] == (0, 44)
    assert not benchmark.report(conn, 2098)["pending"]
    conn.execute("UPDATE games SET home_score=24,away_score=21 WHERE game_id='target'")
    report = benchmark.weekly_report(conn, 2098)
    assert report["games"] == 1 and not report["pending"]
    assert set(report["models"]) == {"Market", "Ridge", "Blend"}
    assert track.record(conn, season=2098)["overall"]["plays"] == 0


def test_week_sync_keeps_full_snapshot(conn, monkeypatch, tmp_path):
    from edgelord import ratings
    monkeypatch.setattr(sync, "SNAPSHOT_DIR", tmp_path)
    monkeypatch.setattr(sync, "_client", lambda: None)
    monkeypatch.setattr(ratings, "payload", lambda season: {"week": 2})
    conn.execute("INSERT INTO games(game_id,season,week,game_type,gameday,home_team,away_team) "
                 "VALUES ('other',2098,3,'REG','2098-09-22','B','A')")
    result = sync.push(conn, 2098, week=2)
    assert result["games"] == 1
    assert len(json.loads((tmp_path / "season-2098.json").read_text())["games"]) == 2
