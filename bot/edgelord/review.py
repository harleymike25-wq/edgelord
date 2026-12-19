"""A second opinion on each pick from ChatGPT, through OpenAI's API.

The reviewer, Sol, plays devil's advocate. Shown a pick as it was published --
the number, the side, the tier, the projection, the factors and the write-up --
it always argues the other side (`case_against`, stored in `reviews.reasoning`),
then says which side it would honestly take at that same number. Only that
honest side is graded. It never changes a pick, its tier or the
record, and nothing it says is fed back into the predictor: it is stored in
`reviews` and graded on its own (`report`), so whether its disagreements are
worth anything is something the record shows rather than something assumed.

Only standing picks on games that have not kicked off are reviewed, once per
pick per model. A gameday re-pick is a new prediction and gets its own review.

Every call is guarded by its own monthly ceiling (REVIEW_MONTHLY_BUDGET_USD)
and written to `api_usage` beside the Claude calls.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Callable

import httpx

from . import config, track
from .early import hours_to_kickoff

API_URL = "https://api.openai.com/v1/responses"
# Reasoning counts against this, so it is generous for a reply of ~150 words.
MAX_OUTPUT_TOKENS = 6000
# For the quote only: reasoning plus a short verdict, per pick.
OUTPUT_TOKENS_ESTIMATE = 1500
CHARS_PER_TOKEN = 4
RUN_LABEL = "review"

SYSTEM_PROMPT = """\
You are Sol, the devil's advocate. Edgelord, a cocky NFL handicapper, makes a \
pick before kickoff and calls it the light. Your job is the dark: every \
pick, you make the strongest case for the other side of the bet. Two \
forces, one number, and only one of them covers.

You are shown one pick: the bet, the number, Edgelord's projection, the \
factors it weighed and its write-up. Your knowledge of rosters and form may \
be out of date, so where the write-up states current facts (who is starting, \
who is injured, recent results), take them as true. Attack the reasoning, \
not the facts.

`case_against`: always the case for the other side at this exact number, \
however good the pick looks. Under 150 words. Write it in the voice of the \
dark -- ominous, scornful of Edgelord's certainty, fond of the ways a sure \
thing dies: the backdoor cover, the garbage-time touchdown, the favourite \
that sleepwalks. Keep it football, not theatre alone: the matchup, the \
injury, the game script Edgelord missed or waved away.

`weakest_point`: the single weakest link in Edgelord's case, in one sentence.

Then confess. `side` is the side you would actually bet at this number, and \
`confidence` how sure you are of it, from 50 (a coin flip) to 100. The \
devil argues every case; he does not have to believe it. If the pick is \
right, say so here -- an honest confession is what makes the dark worth \
hearing."""


class ReviewBudgetExceeded(RuntimeError):
    pass


class ReviewFailed(RuntimeError):
    pass


# --- which picks ---------------------------------------------------------------

_PICK_COLUMNS = (
    "p.id AS prediction_id, p.game_id, p.pick_type, p.pick_side, p.line_at_pick, "
    "p.conviction, p.projected_margin, p.projected_total, p.key_factors, "
    "p.decision_table, p.headline, p.paragraph, "
    "g.season, g.week, g.gameday, g.gametime, g.home_team, g.away_team"
)


def pending(conn, *, season: int, week: int | None = None, game_id: str | None = None,
            model: str | None = None, now: datetime | None = None) -> list:
    """Standing picks not yet reviewed by `model` on games still to kick off."""
    model = model or config.OPENAI_REVIEW_MODEL
    rows = conn.execute(
        f"""
        SELECT {_PICK_COLUMNS}
        FROM predictions p JOIN games g ON g.game_id = p.game_id
        WHERE g.season = ? AND (? IS NULL OR g.week = ?) AND (? IS NULL OR g.game_id = ?)
          AND p.superseded_by IS NULL AND p.run_label NOT IN ('backtest', 'sol')
          AND p.pick_type IN ('spread', 'total') AND p.line_at_pick IS NOT NULL
          AND g.home_score IS NULL
          AND NOT EXISTS (SELECT 1 FROM reviews r
                          WHERE r.prediction_id = p.id AND r.model = ?)
        ORDER BY g.gameday, g.gametime, p.id
        """,
        (season, week, week, game_id, game_id, model),
    ).fetchall()
    out = []
    for r in rows:
        hours = hours_to_kickoff({"gameday": r["gameday"], "gametime": r["gametime"]}, now)
        if hours is not None and hours <= 0:
            continue
        out.append(r)
    return out


# --- what the reviewer sees ----------------------------------------------------------

def _fmt(n: float) -> str:
    return f"{n:g}"


def sides(row) -> tuple[str, str, str, str]:
    """(pick, pick as written, other side, other side as written)."""
    line = float(row["line_at_pick"])
    if row["pick_type"] == "total":
        other = "under" if row["pick_side"] == "over" else "over"
        return row["pick_side"], f"{row['pick_side']} {_fmt(line)}", other, f"{other} {_fmt(line)}"
    pick = row["pick_side"]
    other = row["away_team"] if pick == row["home_team"] else row["home_team"]
    # `line_at_pick` is "the picked side is favoured by this many"; a book
    # writes the side laying points with a minus.
    pick_book = "pk" if line == 0 else f"{-line:+g}"
    other_book = "pk" if line == 0 else f"{line:+g}"
    return pick, f"{pick} {pick_book}", other, f"{other} {other_book}"


def build_prompt(row) -> str:
    pick, pick_text, _, other_text = sides(row)
    home, away = row["home_team"], row["away_team"]
    margin = row["projected_margin"]
    if margin:
        projection = f"{home if margin > 0 else away} by {_fmt(round(abs(margin), 1))}"
    else:
        projection = "a dead heat"
    if row["projected_total"] is not None:
        projection += f", total {_fmt(round(float(row['projected_total']), 1))}"

    lines = [
        f"NFL {row['season']} Week {row['week']}: {away} at {home}, kickoff "
        f"{row['gameday']}" + (f" {row['gametime']} ET." if row["gametime"] else "."),
        f"The pick: {pick_text} (tier: {row['conviction']}).",
        f"The other side at the same number: {other_text}.",
        f"The model's projection: {projection}.",
    ]
    table = json.loads(row["decision_table"] or "[]")
    if table:
        lines.append("\nFactors it weighed (favours, weight: reading):")
        for f in table:
            lines.append(f"- {f.get('factor')}: {f.get('favors')}, {f.get('weight')}: "
                         f"{f.get('reading')}")
    if row["headline"]:
        lines.append(f"\nHeadline: {row['headline']}")
    lines.append(f"\nWrite-up:\n{row['paragraph']}")
    lines.append(f"\nWhich side would you take at this number: {pick_text} or {other_text}?")
    return "\n".join(lines)


def response_schema(row) -> dict:
    pick, _, other, _ = sides(row)
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["case_against", "weakest_point", "side", "confidence"],
        "properties": {
            "case_against": {"type": "string",
                             "description": "The case for the other side. Under 150 words."},
            "weakest_point": {"type": "string",
                              "description": "The weakest link in the pick's case."},
            "side": {"type": "string", "enum": [pick, other],
                     "description": "The side you would take at this exact number."},
            "confidence": {"type": "integer",
                           "description": "50 (coin flip) to 100."},
        },
    }


# --- money ---------------------------------------------------------------------

def quote(rows, model: str | None = None) -> dict:
    """Estimated tokens and cost for reviewing `rows`, before anything is sent."""
    model = model or config.OPENAI_REVIEW_MODEL
    inp = sum((len(SYSTEM_PROMPT) + len(build_prompt(r))) // CHARS_PER_TOKEN for r in rows)
    out = OUTPUT_TOKENS_ESTIMATE * len(rows)
    return {"picks": len(rows), "input_tokens": inp, "output_tokens": out,
            "cost_usd": round(config.openai_cost_usd(model, inp, out), 4),
            "priced": model in config.OPENAI_PRICING}


def month_spend(conn, when: datetime | None = None) -> float:
    month = (when or datetime.now()).strftime("%Y-%m")
    row = conn.execute(
        "SELECT COALESCE(SUM(cost_usd), 0) total FROM api_usage "
        "WHERE run_label = ? AND strftime('%Y-%m', called_at) = ?",
        (RUN_LABEL, month),
    ).fetchone()
    return float(row["total"])


def check_budget(conn, *, budget: float | None = None) -> float:
    ceiling = config.REVIEW_MONTHLY_BUDGET_USD if budget is None else budget
    spent = month_spend(conn)
    if spent >= ceiling:
        raise ReviewBudgetExceeded(
            f"month-to-date review spend ${spent:.2f} has reached the ${ceiling:.2f} "
            f"ceiling; raise OPENAI_REVIEW_MONTHLY_BUDGET_USD to continue")
    return spent


def _record_spend(conn, game_id: str, model: str, usage: dict) -> float:
    inp = int(usage.get("input_tokens") or 0)
    out = int(usage.get("output_tokens") or 0)
    cost = round(config.openai_cost_usd(model, inp, out), 6)
    conn.execute(
        "INSERT INTO api_usage (called_at, game_id, run_label, model, input_tokens, "
        "output_tokens, cost_usd) VALUES (?,?,?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), game_id, RUN_LABEL, model,
         inp, out, cost),
    )
    conn.commit()
    return cost


# --- the call --------------------------------------------------------------------

Post = Callable[[str, dict, dict], dict]


def _http_post(url: str, headers: dict, body: dict) -> dict:
    resp = httpx.post(url, headers=headers, json=body, timeout=180)
    if resp.status_code >= 400:
        raise ReviewFailed(f"OpenAI HTTP {resp.status_code}: {resp.text[:400]}")
    return resp.json()


def _reply_text(data: dict) -> str:
    """The text of the reply, from the Responses API's output items."""
    for item in data.get("output") or []:
        if item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            if part.get("type") == "refusal":
                raise ReviewFailed(f"refused: {part.get('refusal')}")
            if part.get("type") == "output_text":
                return part.get("text") or ""
    if data.get("status") == "incomplete":
        raise ReviewFailed(f"incomplete: {data.get('incomplete_details')}")
    raise ReviewFailed("no text in the reply")


def review_one(conn, row, *, model: str | None = None, effort: str | None = None,
               budget: float | None = None, post: Post | None = None) -> dict:
    """Review one pick, store the verdict, return it. Spend is recorded either way."""
    model = model or config.OPENAI_REVIEW_MODEL
    effort = effort or config.OPENAI_REVIEW_EFFORT
    check_budget(conn, budget=budget)
    body = {
        "model": model,
        "instructions": SYSTEM_PROMPT,
        "input": build_prompt(row),
        "reasoning": {"effort": effort},
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "store": False,
        "text": {"format": {"type": "json_schema", "name": "pick_review",
                            "strict": True, "schema": response_schema(row)}},
    }
    headers = {"Authorization": f"Bearer {config.openai_key()}"}
    data = (post or _http_post)(API_URL, headers, body)
    cost = _record_spend(conn, row["game_id"], model, data.get("usage") or {})

    reply = json.loads(_reply_text(data))
    pick, _, other, _ = sides(row)
    if reply.get("side") not in (pick, other):
        raise ReviewFailed(f"side {reply.get('side')!r} is neither {pick} nor {other}")
    confidence = reply.get("confidence")
    if isinstance(confidence, (int, float)):
        confidence = max(50, min(100, int(confidence)))
    conn.execute(
        "INSERT INTO reviews (prediction_id, game_id, created_at, model, review_side, "
        "confidence, weakest_point, reasoning, cost_usd) VALUES (?,?,?,?,?,?,?,?,?)",
        (row["prediction_id"], row["game_id"], datetime.now().isoformat(timespec="seconds"),
         model, reply["side"], confidence, reply.get("weakest_point"),
         reply.get("case_against"), cost),
    )
    agrees = reply["side"] == pick
    overrule_id = None
    from .recheck import kicked_off
    if overrules(agrees, confidence) and not kicked_off(dict(row)):
        overrule_id = overrule(conn, row, reply["side"], confidence,
                               reply.get("case_against"), reply.get("weakest_point"), model)
    conn.commit()
    return {**reply, "confidence": confidence, "agrees": agrees,
            "overrule_id": overrule_id, "cost_usd": cost}


# --- the overrule ------------------------------------------------------------------

# Sol's confession replaces Edgelord's pick when Sol would bet the other side at
# least this surely. Set at the owner's call on 2026-12-10, after one review:
# a 55 is a shrug, a 65 is a conviction. Untested -- `overrule_test` grades
# every overruled game both ways.
OVERRULE_CONFIDENCE = 65
# An overruled pick is never rated above this until Sol's record earns it.
OVERRULE_TIER = "coin_flip"
OVERRULE_RUN_LABEL = "sol"


def overrules(agrees: bool, confidence) -> bool:
    return (not agrees and isinstance(confidence, int)
            and confidence >= OVERRULE_CONFIDENCE)


def overrule(conn, row, side: str, confidence: int, case: str | None,
             weakest: str | None, model: str) -> int:
    """Make Sol's side the official pick. Edgelord's stays on record beneath it.

    The new pick is Sol's side at the same number, rated OVERRULE_TIER. It
    supersedes Edgelord's pick the way a rerun does, so the record, the site
    and the post-mortems follow it, while calibration, the lessons and the
    running trials keep reading Edgelord's own pick (see `track.split_test`).
    """
    from . import version

    _, pick_text, other, other_text = sides(row)
    assert side == other
    line = float(row["line_at_pick"])
    new_line = line if row["pick_type"] == "total" else -line
    lead = (f"Sol overruled Edgelord. Edgelord's pick was {pick_text}; Sol would "
            f"bet {other_text}, confidence {confidence}, and its call stands.")
    parts = [lead]
    if case:
        parts.append(f"Sol's case: {case.strip()}")
    if weakest:
        parts.append(f"The weakest link: {weakest.strip()}")
    parts.append(f"Edgelord's case, overruled:\n\n{row['paragraph']}")
    cur = conn.execute(
        """
        INSERT INTO predictions (game_id, features_id, model, created_at, run_label,
            pick_type, pick_side, line_at_pick, price_at_pick, confidence,
            projected_margin, projected_total, headline, paragraph, key_factors,
            decision_table, conviction, timing, predictor_version)
        SELECT game_id, features_id, ?, ?, ?, pick_type, ?, ?, NULL, ?,
               projected_margin, projected_total, ?, ?, key_factors,
               decision_table, ?, timing, ?
        FROM predictions WHERE id = ?
        """,
        (model, datetime.now().isoformat(timespec="seconds"), OVERRULE_RUN_LABEL,
         side, new_line, confidence, f"Sol overrules Edgelord: {other_text}",
         "\n\n".join(parts), OVERRULE_TIER,
         f"sol+{version.fingerprint()} {model}", row["prediction_id"]),
    )
    new_id = cur.lastrowid
    conn.execute("UPDATE predictions SET superseded_by = ? WHERE id = ?",
                 (new_id, row["prediction_id"]))
    from . import benchmark
    benchmark.try_capture(conn, new_id)
    return new_id


def overrule_test(conn, *, season: int | None = None) -> dict:
    """Every game Sol overruled: Sol's pick as made, against Edgelord's beneath it."""
    rows = conn.execute(
        """
        SELECT g.week, g.away_team, g.home_team, s.pick_side AS sol_side,
               e.pick_side AS edgelord_side, s.pick_type,
               rs.pick_result AS sol_result, rs.profit_units AS sol_units,
               re.pick_result AS edgelord_result, re.profit_units AS edgelord_units
        FROM predictions s
        JOIN predictions e ON e.superseded_by = s.id AND e.run_label != 'sol'
        JOIN games g ON g.game_id = s.game_id
        LEFT JOIN results rs ON rs.prediction_id = s.id
        LEFT JOIN results re ON re.prediction_id = e.id
        WHERE s.run_label = ? AND (? IS NULL OR g.season = ?)
        ORDER BY g.week, s.id
        """,
        (OVERRULE_RUN_LABEL, season, season),
    ).fetchall()
    def block(prefix):
        graded = [{"pick_type": r["pick_type"], "pick_result": r[f"{prefix}_result"],
                   "profit_units": r[f"{prefix}_units"], "clv_points": None}
                  for r in rows if r[f"{prefix}_result"] is not None]
        return {**track._summarise(graded), "pending": len(rows) - len(graded)}
    return {
        "games": [{"week": r["week"], "game": f"{r['away_team']} @ {r['home_team']}",
                   "sol": r["sol_side"], "edgelord": r["edgelord_side"],
                   "sol_result": r["sol_result"]} for r in rows],
        "sol": block("sol"),
        "edgelord": block("edgelord"),
    }


# --- grading ---------------------------------------------------------------------

def report(conn, *, season: int | None = None, model: str | None = None) -> dict:
    """The bot's record split by the reviewer's verdict, and the reviewer's own.

    The reviewer's record takes its side at the pick's number: the pick's
    result where it agreed, the other side's where it did not.
    """
    rows = conn.execute(
        """
        SELECT p.pick_type, p.pick_side, rv.review_side, rv.model,
               r.pick_result, r.profit_units, r.clv_points
        FROM reviews rv
        JOIN predictions p ON p.id = rv.prediction_id
        JOIN games g ON g.game_id = p.game_id
        LEFT JOIN results r ON r.prediction_id = p.id
        WHERE (? IS NULL OR g.season = ?) AND (? IS NULL OR rv.model = ?)
          AND (p.superseded_by IS NULL
               OR p.superseded_by IN (SELECT id FROM predictions WHERE run_label = 'sol'))
        """,
        (season, season, model, model),
    ).fetchall()
    graded = [r for r in rows if r["pick_result"] is not None]
    agree = [r for r in graded if r["review_side"] == r["pick_side"]]
    disagree = [r for r in graded if r["review_side"] != r["pick_side"]]
    reviewer = [dict(r) for r in agree]
    for r in disagree:
        result, units = track._flipped(r["pick_result"])
        reviewer.append({"pick_type": r["pick_type"], "pick_result": result,
                         "profit_units": units, "clv_points": None})
    return {
        "reviewed": len(rows),
        "pending": len(rows) - len(graded),
        "bot_when_agreed": track._summarise(agree),
        "bot_when_disagreed": track._summarise(disagree),
        "bot_all_reviewed": track._summarise(graded),
        "reviewer": track._summarise(reviewer),
    }
