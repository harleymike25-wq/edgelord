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
    from edgelord import recheck
    check = recheck.kicked_off
    monkeypatch.setattr(recheck, "kicked_off", lambda game, now=NOW: check(game, now))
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
    review.review_one(conn, row, post=_fake(_reply("BBB", confidence=60))[0])
    doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
    assert doc["review"]["agrees"] is False and doc["review"]["side"] == "BBB"
    assert doc["review"]["case_against"] == "the dark" and doc["review"]["result"] is None

    # AAA +3 at BBB, BBB wins 31-10: the pick loses, Sol's side wins.
    conn.execute("UPDATE games SET home_score=31, away_score=10 WHERE game_id='g'")
    track.grade(conn)
    doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
    assert doc["result"]["pick_result"] == "loss" and doc["review"]["result"] == "win"


class TestOverrule:
    """Historical overrides remain readable. New reviews are advisory."""

    def _review(self, conn, side, confidence):
        _pick(conn, "g", side="AAA", line=-3.0)          # AAA +3 at BBB
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        return review.review_one(conn, row, post=_fake(_reply(side, confidence))[0])

    def _standing(self, conn):
        return conn.execute(
            "SELECT * FROM predictions WHERE game_id='g' AND superseded_by IS NULL").fetchone()

    def test_disagreeing_at_95_is_advisory(self, conn):
        out = self._review(conn, "BBB", 95)
        assert out["overrule_id"] is None
        assert self._standing(conn)["pick_side"] == "AAA"

    def _historical_override(self, conn):
        self._review(conn, "BBB", 80)
        original = self._standing(conn)
        replacement = conn.execute("""
            INSERT INTO predictions(game_id,model,created_at,run_label,pick_type,pick_side,
                conviction,line_at_pick,paragraph)
            VALUES ('g','m','2026-12-12T12:00:00','sol','spread','BBB','coin_flip',3,'legacy')
        """).lastrowid
        conn.execute("UPDATE predictions SET superseded_by=? WHERE id=?", (replacement, original["id"]))

    def test_below_65_or_agreeing_leaves_the_pick(self, conn):
        out = self._review(conn, "BBB", 64)
        assert out["overrule_id"] is None and self._standing(conn)["pick_side"] == "AAA"

    def test_agreeing_never_overrules(self, conn):
        self._review(conn, "AAA", 95)
        assert self._standing(conn)["run_label"] == "blind"

    def test_an_overruled_pick_is_not_reviewed_again(self, conn):
        self._review(conn, "BBB", 80)
        assert review.pending(conn, season=2026, week=14, now=NOW) == []

    def test_record_follows_sol_while_trials_keep_edgelord(self, conn):
        self._historical_override(conn)
        conn.execute("UPDATE games SET home_score=31, away_score=10 WHERE game_id='g'")
        track.grade(conn)                                 # BBB -3 wins, AAA +3 loses
        assert track.record(conn, season=2026)["overall"]["record"] == "1-0"
        test = review.overrule_test(conn, season=2026)
        assert (test["sol"]["record"], test["edgelord"]["record"]) == ("1-0", "0-1")
        # Edgelord's own pick still feeds the split trial (margin +2: BBB wins,
        # AAA +3 is a split) and the reviewer's report.
        assert track.split_test(conn)["as_picked"]["record"] == "0-1"
        rep = review.report(conn, season=2026)
        assert rep["bot_when_disagreed"]["record"] == "0-1"
        assert rep["reviewer"]["record"] == "1-0"

    def test_sync_shows_the_overrule(self, conn):
        from edgelord import sync

        self._historical_override(conn)
        doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
        assert doc["prediction"]["pick_side"] == "BBB"
        assert doc["review"]["overruled"] is True and doc["review"]["agrees"] is False
        assert doc["review"]["edgelord_side"] == "AAA"
        conn.execute("UPDATE games SET home_score=31, away_score=10 WHERE game_id='g'")
        track.grade(conn)
        doc = [d for d in sync._game_documents(conn, 2026, 14) if d["game_id"] == "g"][0]
        assert doc["review"]["result"] == "win"

    def test_calibration_still_reads_edgelords_pick(self, conn):
        from edgelord import calibration

        _pick(conn, "g", side="AAA", line=-3.0)
        conn.execute("""UPDATE predictions SET factor_points = '{"raw": {"team_strength": 2.0}}'
                        WHERE game_id = 'g'""")
        row = review.pending(conn, season=2026, week=14, now=NOW)[0]
        review.review_one(conn, row, post=_fake(_reply("BBB", 80))[0])
        conn.execute("UPDATE games SET home_score=31, away_score=10 WHERE game_id='g'")
        rows = conn.execute(
            "SELECT p.run_label FROM predictions p JOIN games g ON g.game_id = p.game_id "
            "WHERE p.run_label = 'blind' AND (p.superseded_by IS NULL OR p.superseded_by IN "
            "(SELECT id FROM predictions WHERE run_label = 'sol')) AND p.factor_points IS NOT NULL"
        ).fetchall()
        assert len(rows) == 1
        assert calibration.current(conn)["n_games"] == 1
