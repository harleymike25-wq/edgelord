import pytest

from edgelord import benchmark, config, consensus, db, sync, track
from edgelord.models import advanced


def panel(*margins, actual=6):
    forecasts = {k: (m, 45) for k, m in zip(consensus.MODELS, margins)}
    return consensus.decision(forecasts, 0, 3, actual)


def test_blend_is_visible_but_cannot_double_vote():
    d = panel(2, 5, 1, 4)
    assert d["group"] == "Split"
    assert d["votes"] == {"Edgelord": -1, "Ridge": 1, "Efficiency": -1, "Blend": 1}
    assert d["side"] == -1 and d["outcome"] == "loss"
    assert d["span"] == 4
    assert panel(2, 5, 3, 4)["side"] == 0


def test_abstentions_and_missing():
    assert panel(5, 4, 6, 3)["group"] == "On line"
    assert panel(3, 3, 3, 3)["outcome"] is None
    assert panel(1, 1, 1)["group"] == "Incomplete"
    assert panel(1, 1, 1)["side"] == 0
    assert panel(5, 6, 7, 8, actual=None)["outcome"] is None


@pytest.mark.parametrize("actual,expected", [(3, "push"), (1, "win"), (4, "loss")])
def test_away_spread(actual, expected):
    d = panel(1, 2, -3, 2.5, actual=actual)
    assert d["group"] == "Unanimous" and d["outcome"] == expected


def test_frozen_inputs_and_isolated_grading(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init()
    with db.session() as c:
        c.execute("""INSERT INTO games(game_id,season,week,game_type,gameday,gametime,home_team,
                     away_team,spread_line,total_line) VALUES ('g',2026,15,'REG','2026-12-20',
                     '13:00','BUF','CHI',8,50)""")
        c.execute("""INSERT INTO predictions(game_id,model,created_at,run_label,projected_margin,
                     projected_total,paragraph) VALUES ('g','m','2026-12-18','blind',2,42,'x')""")
        assert not consensus.panels(c, 2026)
        for recipe, margin in [(benchmark.RECIPE, 4), (advanced.RECIPE, 1)]:
            c.execute("INSERT INTO weekly_forecasts VALUES ('g',?,'2026-12-18',400,5,45,?,42)",
                      (recipe, margin))
        assert consensus.panels(c, 2026)["g"]["spread"]["group"] == "Incomplete"
        c.execute("INSERT INTO benchmark_forecasts VALUES (1,?,'2026-12-18',400,3,44,9,49)",
                  (benchmark.RECIPE,))
        p = consensus.panels(c, 2026)["g"]
        assert p["moved"] and p["line"] == 3 and p["total"] == 44
        assert p["forecasts"]["Blend"] == (4.5, 43.5)
        assert p["winner"]["group"] == "Unanimous"
        assert p["spread"]["group"] == "Split"
        assert p["totals"]["side"] == -1
        c.execute("UPDATE games SET home_score=23,away_score=21,spread_line=-6,total_line=38")
        before = track.record(c, season=2026)
        final = sync._game_documents(c, 2026, 15)[0]["consensus"]
        assert final["forecasts"] == p["forecasts"]
        assert final["spread"]["outcome"] == final["winner"]["outcome"] == "win"
        assert final["totals"]["outcome"] == "push"
        assert track.record(c, season=2026) == before
        c.execute("UPDATE predictions SET run_label='backtest'")
        assert "Edgelord" not in consensus.panels(c, 2026)["g"]["forecasts"]
