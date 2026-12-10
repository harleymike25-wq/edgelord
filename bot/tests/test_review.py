"""ChatGPT's second opinion: which picks it sees, what it is sent, what it
costs, and how it is graded. No call leaves the machine: `post` is faked."""

import json
from datetime import datetime

import pytest

from edgelord import config, db, review, track
from edgelord.early import EASTERN

NOW = datetime(2026, 12, 13, 9, 0, tzinfo=EASTERN)


@pytest.fixture()
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    db.init()
    with db.session() as c:
        yield c


def _pick(conn, name, *, side="AAA", line=-3.0, pick_type="spread", gametime="13:00",
          week=14, score=None, superseded_by=None, run_label="blind"):
    """BBB hosts AAA. `line` is "the picked side is favoured by"."""
    conn.execute(
        "INSERT INTO games (game_id, season, week, gameday, gametime, home_team, away_team, "
        "home_score, away_score, spread_line, total_line) "
        "VALUES (?,2026,?,'2026-12-13',?,'BBB','AAA',?,?,3,45.5)",
        (name, week, gametime, *(score or (None, None))),
    )
    table = json.dumps([{"factor": "Quarterback", "favors": "BBB", "weight": "strong",
                         "reading": "BBB's starter is back"}])
    return conn.execute(
        "INSERT INTO predictions (game_id, model, created_at, run_label, pick_type, "
        "pick_side, conviction, line_at_pick, price_at_pick, projected_margin, "
        "projected_total, headline, paragraph, decision_table, superseded_by) "
        "VALUES (?,'m','2026-12-12T10:00:00',?,?,?,'coin_flip',?,-110,2.0,44,'h',"
        "'the write-up',?,?)",
        (name, run_label, pick_type, side, line, table, superseded_by),
    ).lastrowid


def _reply(side, confidence=60, usage=(3000, 900)):
    text = json.dumps({"case_against": "the dark", "weakest_point": "w",
                       "side": side, "confidence": confidence})
    return {"status": "completed",
            "output": [{"type": "reasoning", "summary": []},
                       {"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": usage[0], "output_tokens": usage[1]}}


def _fake(reply):
    sent = []

    def post(url, headers, body):
        sent.append({"url": url, "headers": headers, "body": body})
        return reply
    return post, sent


class TestWhichPicks:
    def test_only_standing_unplayed_unreviewed_picks_before_kickoff(self, conn):
        _pick(conn, "ok")
        _pick(conn, "kicked-off", gametime="08:00")
        _pick(conn, "played", score=(20, 17))
        _pick(conn, "backtest", run_label="backtest")
        _pick(conn, "other-week", week=15)
        new = _pick(conn, "replaced")
        _pick(conn, "replaced-old", superseded_by=new)
        names = [r["game_id"] for r in review.pending(conn, season=2026, week=14, now=NOW)]
        assert names == ["ok", "replaced"]

    def test_a_reviewed_pick_is_not_sent_again(self, conn):
        _pick(conn, "ok")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        post, _ = _fake(_reply("BBB"))
        review.review_one(conn, row, post=post)
        assert review.pending(conn, season=2026, week=14, now=NOW) == []


class TestWhatIsSent:
    def test_prompt_states_both_sides_at_the_pick_number(self, conn):
        _pick(conn, "ok", side="AAA", line=-3.0)
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        prompt = review.build_prompt(row)
        assert "The pick: AAA +3" in prompt and "other side at the same number: BBB -3" in prompt
        assert "BBB by 2" in prompt and "Quarterback: BBB, strong" in prompt
        assert "the write-up" in prompt

    def test_total_pick_sides(self, conn):
        _pick(conn, "t", side="under", line=45.5, pick_type="total")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        assert review.sides(row) == ("under", "under 45.5", "over", "over 45.5")

    def test_request_shape(self, conn):
        _pick(conn, "ok")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        post, sent = _fake(_reply("AAA"))
        review.review_one(conn, row, model="gpt-6.2-sol", effort="medium", post=post)
        body = sent[0]["body"]
        assert sent[0]["url"].endswith("/v1/responses")
        assert sent[0]["headers"]["Authorization"] == "Bearer test-key"
        assert body["model"] == "gpt-6.2-sol" and body["reasoning"] == {"effort": "medium"}
        fmt = body["text"]["format"]
        assert fmt["strict"] and fmt["schema"]["properties"]["side"]["enum"] == ["AAA", "BBB"]
        assert "temperature" not in body
        assert list(fmt["schema"]["required"]) == [
            "case_against", "weakest_point", "side", "confidence"]
        assert "devil's advocate" in body["instructions"]
        stored = conn.execute("SELECT reasoning FROM reviews").fetchone()["reasoning"]
        assert stored == "the dark"


class TestMoney:
    def test_spend_is_recorded_and_priced_as_sol(self, conn):
        _pick(conn, "ok")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        post, _ = _fake(_reply("AAA", usage=(10_000, 2_000)))
        out = review.review_one(conn, row, model="gpt-6.2-sol", post=post)
        assert out["cost_usd"] == pytest.approx(0.02 + 0.02)
        assert review.month_spend(conn) == pytest.approx(0.04)

    def test_unknown_model_is_priced_at_the_dearest_tier(self):
        assert config.openai_price("gpt-unknown") == config.OPENAI_PRICE_UNKNOWN

    def test_budget_stops_before_the_call(self, conn):
        _pick(conn, "ok")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        post, sent = _fake(_reply("AAA"))
        with pytest.raises(review.ReviewBudgetExceeded):
            review.review_one(conn, row, budget=0.0, post=post)
        assert sent == []

    def test_a_failed_reply_still_records_its_spend(self, conn):
        _pick(conn, "ok")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        bad = {"status": "incomplete", "output": [],
               "incomplete_details": {"reason": "max_output_tokens"},
               "usage": {"input_tokens": 1000, "output_tokens": 6000}}
        post, _ = _fake(bad)
        with pytest.raises(review.ReviewFailed):
            review.review_one(conn, row, post=post)
        assert review.month_spend(conn) > 0
        assert conn.execute("SELECT COUNT(*) n FROM reviews").fetchone()["n"] == 0

    def test_quote_needs_no_call(self, conn):
        _pick(conn, "a")
        _pick(conn, "b")
        q = review.quote(review.pending(conn, season=2026, week=14, now=NOW), "gpt-6.2-sol")
        assert q["picks"] == 2 and q["priced"] and q["cost_usd"] > 0


def test_report_grades_the_reviewer_at_the_pick_number(conn):
    # AAA +3 at BBB. Scores BBB 24-22: AAA +3 covers. BBB 31-10: it does not.
    for name, score, reviewer_side in (("agree-win", (24, 22), "AAA"),
                                       ("disagree-win", (24, 22), "BBB"),
                                       ("disagree-loss", (31, 10), "BBB")):
        _pick(conn, name)
        row = review.pending(conn, season=2026, week=14, game_id=name, now=NOW)[0]
        review.review_one(conn, row, post=_fake(_reply(reviewer_side))[0])
        conn.execute("UPDATE games SET home_score=?, away_score=? WHERE game_id=?",
                     (*score, name))
    track.grade(conn)

    out = review.report(conn, season=2026)
    assert (out["reviewed"], out["pending"]) == (3, 0)
    assert out["bot_when_agreed"]["record"] == "1-0"
    assert out["bot_when_disagreed"]["record"] == "1-1"
    assert out["reviewer"]["record"] == "2-1"


def test_sync_carries_the_review_and_grades_sols_side(conn):
    from edgelord import sync

    _pick(conn, "g")
    row = review.pending(conn, season=2026, week=14, now=NOW)[0]
    review.review_one(conn, row, post=_fake(_reply("BBB", confidence=70))[0])
    doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
    assert doc["review"]["agrees"] is False and doc["review"]["side"] == "BBB"
    assert doc["review"]["case_against"] == "the dark" and doc["review"]["result"] is None

    # AAA +3 at BBB, BBB wins 31-10: the pick loses, Sol's side wins.
    conn.execute("UPDATE games SET home_score=31, away_score=10 WHERE game_id='g'")
    track.grade(conn)
    doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
    assert doc["result"]["pick_result"] == "loss" and doc["review"]["result"] == "win"
