import json

import pytest

from edgelord import config, consensus, db, review, sol, track


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "sol.db")
    monkeypatch.setattr(config, "openai_key", lambda: "test")
    monkeypatch.setattr(config, "MONTHLY_BUDGET_USD", 25)
    monkeypatch.setattr(config, "REVIEW_MONTHLY_BUDGET_USD", 5)
    db.init()
    with db.session() as c:
        c.execute("""INSERT INTO games(game_id,season,week,game_type,gameday,gametime,home_team,away_team)
                     VALUES ('g',2099,2,'REG','2099-09-18','13:00','BUF','CHI')""")
        payload = {"game": {"home_team": "BUF", "away_team": "CHI"},
                   "home": {"splits": {"as_favorite": {"ats": 2}}},
                   "market": {"current_spread_home": 3}, "review": "OLD_REVIEW"}
        c.execute("INSERT INTO features(game_id,built_at,payload) VALUES('g','2099-09-14',?)",
                  (json.dumps(payload),))
        c.execute("""INSERT INTO predictions(game_id,features_id,model,created_at,run_label,pick_type,
                     pick_side,line_at_pick,projected_margin,projected_total,paragraph)
                     VALUES ('g',1,'m','2099-09-14','blind','spread','BUF',3,7,47,'OFFICIAL_CASE')""")
        c.execute("""INSERT INTO benchmark_forecasts VALUES (1,?,'2099-09-14',500,3,45,4,43)""",
                  (consensus.benchmark.RECIPE,))
        c.commit()
        yield c


def response(**data):
    return {"status": "completed", "usage": {"input_tokens": 1000, "output_tokens": 200},
            "output": [{"type": "message", "content": [
                {"type": "output_text", "text": json.dumps(data)}]}]}


def test_two_distinct_calls_and_separate_grades(conn):
    original = dict(conn.execute("SELECT * FROM predictions").fetchone())
    sent = []

    def post(url, headers, body):
        sent.append(body)
        assert body["store"] is False and "previous_response_id" not in body
        if len(sent) == 1:
            assert all(x not in body["input"] for x in ("market", "ats", "OFFICIAL_CASE", "OLD_REVIEW"))
            return response(home=28, away=21, reasoning="sol data")
        with db.session() as separate:
            assert separate.execute("SELECT side FROM sol_v1").fetchone()[0] == "BUF"
        assert "OFFICIAL_CASE" in body["input"] and "sol data" in body["input"]
        return response(side="CHI", confidence=99, case_against="new", weakest_point="x")

    row = sol.pending(conn, 2099)[0]
    sol.run_one(conn, row, "gpt-6.2-sol", "medium", post)
    sol.run_one(conn, row, "gpt-6.2-sol", "medium", post)
    assert len(sent) == 2
    assert review.month_spend(conn) == pytest.approx(.008)
    assert dict(conn.execute("SELECT * FROM predictions").fetchone()) == original
    assert conn.execute("SELECT count(*) FROM predictions").fetchone()[0] == 1
    assert consensus.panels(conn, 2099)["g"]["forecasts"]["Sol"] == (7, 49)
    conn.execute("UPDATE games SET home_score=22,away_score=21")
    track.grade(conn)
    doc = sol.documents(conn, 2099)["g"]
    assert doc["blind_result"] == "loss" and doc["review_result"] == "win"
    assert track.record(conn, season=2099)["overall"]["record"] == "0-1"


def test_failed_review_resumes_only_second_stage(conn):
    def post(url, headers, body):
        if body["text"]["format"]["name"] == "sol_forecast":
            return response(home=21, away=18, reasoning="exact")
        raise TimeoutError()

    row = sol.pending(conn, 2099)[0]
    with pytest.raises(TimeoutError):
        sol.run_one(conn, row, "gpt-6.2-sol", "medium", post)
    assert sol.documents(conn, 2099)["g"]["side"] == "pass"
    conn.execute("UPDATE sol_claims SET started_at='2000-01-01'")
    conn.commit()

    def retry(url, headers, body):
        assert body["text"]["format"]["name"] == "sol_review"
        return response(side="BUF", confidence=59, case_against="ok", weakest_point="x")

    sol.run_one(conn, row, "gpt-6.2-sol", "medium", retry)
    assert not sol.pending(conn, 2099)
    assert conn.execute("SELECT count(*) FROM api_usage WHERE run_label='sol-blind'").fetchone()[0] == 1


def test_budget_and_kickoff(conn, monkeypatch):
    row = sol.pending(conn, 2099)[0]
    monkeypatch.setattr(config, "REVIEW_MONTHLY_BUDGET_USD", .001)
    with pytest.raises(review.ReviewBudgetExceeded):
        sol.run_one(conn, row, "gpt-6.2-sol", "medium", lambda *a: pytest.fail())
    conn.execute("UPDATE games SET gameday='2000-01-01'")
    assert not sol.pending(conn, 2099)


def test_consensus_blind_only_and_ties():
    votes = {"Sol": (2, 45), "Edgelord": (2, 46), "Ridge": (5, 40),
             "Blend": (4, 42), "Efficiency": (6, 41)}
    d = consensus.decision(votes, 0, 3, 1)
    assert d["side"] == 0 and d["actual_side"] == -1 and d["outcome"] is None
    votes["Efficiency"] = (1, 41)
    assert consensus.decision(votes, 0, 3, 1)["outcome"] == "win"


def test_away_line_and_total():
    row = dict(pick_type="spread", pick_side="CHI", home_team="BUF", away_team="CHI", line_at_pick=-3)
    assert sol._choice(row, 21, 19) == "CHI"
    assert sol._choice(row, 21, 17) == "BUF"
    row.update(pick_type="total", line_at_pick=41)
    assert sol._choice(row, 21, 19) == "under"
    assert sol._choice(row, 21, 21) == "over"
