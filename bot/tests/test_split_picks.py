"""Split picks: the points with the side the projection expects to lose.

From blind-v10 they are still made but never rated above coin_flip, and the
projected winner on the same games is graded beside them (track.split_test).
"""

import pytest

from edgelord import config, db, shadow, track
from test_shadow import AWAY, HOME, _out, _pack


class TestCap:
    def test_split_pick_is_capped_at_coin_flip(self):
        # Line BBB -3; with nothing else the margin is BBB by 1.5: the winner is
        # BBB, the pick AAA +3 with edge 1.5 and the Elo agreeing -- a lean
        # before the cap.
        calc = shadow.assemble(_pack(3.0), _out(), {"projected_home": 1.0})
        assert (calc["winner"], calc["pick_side"], calc["edge"]) == (HOME, AWAY, 1.5)
        assert calc["split"] == {"projected_winner": HOME, "uncapped_tier": "lean"}
        assert calc["tier"] == "coin_flip"

    def test_pick_on_the_projected_winner_is_not_touched(self):
        # Margin AAA by 1.5 against a BBB -3 line: AAA is winner and pick.
        calc = shadow.assemble(_pack(3.0), _out(quarterback=-3.0), {"projected_home": -1.0})
        assert (calc["winner"], calc["pick_side"], calc["split"]) == (AWAY, AWAY, None)
        assert calc["tier"] == "best_bet"

    def test_split_is_stored_with_the_pick(self):
        calc = shadow.assemble(_pack(3.0), _out(), {"projected_home": 1.0})
        pred = shadow.to_prediction(_pack(3.0), _out(), calc)
        assert pred["conviction"] == "coin_flip"
        assert pred["factor_points"]["split"]["uncapped_tier"] == "lean"


@pytest.fixture()
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init()
    with db.session() as c:
        yield c


def _pick(conn, name, *, week=14, side="AAA", margin=2.0, score=(24, 21),
          run_label="blind", market="spread"):
    """BBB at home, -3. A positive margin projects BBB to win."""
    conn.execute(
        "INSERT INTO games (game_id, season, week, gameday, home_team, away_team, "
        "home_score, away_score, spread_line, total_line) "
        "VALUES (?,2026,?,'2026-12-13','BBB','AAA',?,?,3,45.5)",
        (name, week, *(score or (None, None))),
    )
    line = -3.0 if side == "AAA" else 3.0
    conn.execute(
        "INSERT INTO predictions (game_id, model, created_at, run_label, pick_type, "
        "pick_side, conviction, line_at_pick, price_at_pick, projected_margin, paragraph) "
        "VALUES (?,'m','2026-12-13T10:00:00',?,?,?,'coin_flip',?,-110,?,'p')",
        (name, run_label, market, side, line, margin),
    )


def test_split_test_grades_both_sides_of_split_picks_only(conn):
    _pick(conn, "split-covers", score=(24, 22))          # AAA +3 covers, BBB -3 loses
    _pick(conn, "split-misses", score=(31, 10))          # AAA +3 loses, BBB -3 wins
    _pick(conn, "split-pending", score=None)
    _pick(conn, "winner-pick", side="BBB", margin=6.0)   # not a split
    _pick(conn, "before-start", week=13)
    _pick(conn, "backtest", run_label="backtest")
    track.grade(conn)

    out = track.split_test(conn)
    assert [g["game"] for g in out["games"]] == ["AAA @ BBB"] * 3
    assert (out["as_picked"]["record"], out["as_picked"]["pending"]) == ("1-1", 1)
    assert out["projected_winner"]["record"] == "1-1"
    assert out["as_picked"]["units"] == out["projected_winner"]["units"] == pytest.approx(-0.09)
    assert [g["flipped_result"] for g in out["games"]] == ["loss", "win", None]
