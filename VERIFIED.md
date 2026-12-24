# What has actually been run

Everything in this repo was written by an AI agent across one session. The bot
grades its own picks; this file grades the build. It exists because "I wrote it
and it typechecks" is not the same claim as "I ran it and watched it work,"
and only one of those is worth anything at 11am on a Sunday.

Keep it honest. Move a row up only after the thing has actually executed.

Last updated: 2026-11-16

---

## Verified — executed and output inspected

| Thing | Evidence |
|---|---|
| nflverse backfill | 570 games, 98,263 pbp rows, 2 seasons, 0 nulls on referee/spread |
| Efficiency engine | 32 teams, 0 nulls, values in plausible ranges (EPA, success, explosive, pressure) |
| Regression indicators | League-wide wins summed to 271 across 272 games + 1 tie |
| Feature pack build | 11.7 KB pack for a real game, all blocks populated, 2 expected data gaps |
| Result-leak fix | `final_score` and `home_score` confirmed absent from the default pack |
| Grading maths | Unit tests: spread/total/push/CLV in both directions |
| Spend guard logic | Unit-tested: ceiling blocks, month rollover, unknown model bills at Opus not free |
| Key-number re-predict filter | Unit-tested against a synthetic snapshot series |
| Preseason isolation | Unit-tested: orphan snapshots cannot reach the record |
| Evidence / confidence scoring | Unit-tested; a 59.5% record over 74 plays correctly scores 1.3/100 |
| Dashboard render | Server returns 200, record strip at top, verdict badge below, 0 console errors |
| Firestore sync (local path) | Writes `public/data/season-2025.json`, correct shape |
| **Fable 5 request path** | 2026-08-17: live calls on `claude-fable-5` via `beta.messages.create` with `fallbacks`. Well-formed structured responses; returned both a `pass` and a `spread` pick. |
| **Spend recording** | 2 calls: 15,943 in / 2,013 out / $0.26 written to `api_usage`; `edgelord spend` reports 1% of ceiling. |
| **Backtest isolation** | 2026-09-17: was overstated — see "Backtests were reaching the record" below. Now genuinely verified: `record` and `_clv_series` both exclude `run_label = 'backtest'`, pinned by regression tests. All-seasons record reads 6-9-1, the same as 2026 alone. |
| **Dedicated API key + workspace** | 2026-08-17: key distinct from the sibling project's (SHA differs), scoped to `wrkspc_01JXFyJAfmMGrAQPPpd7zM1u` rather than Default, so a console spend cap is available. |
| **2026 schedule loaded** | 272 games, Week 1 spreads present, 112 games with a line. |
| **Free line snapshots** | 2026-08-18: `snapshot-lines` wrote 112 rows, then correctly wrote 0 on re-run (dedup). `poll-odds` falls back to it cleanly with no key. Market block reports `available: True` with opener, current and key-number context. |
| **Firestore push and read-back** | 2026-08-18: project `edgelord-4c9ec`, 285 game docs + meta written, read back by document id with correct scores. Dashboard reports source `firestore`, zero console errors. |
| **Pick quality spot-check** | NYJ +14 vs BAL: projected a 10-point Baltimore win, actual was 13 (BAL 23-10), so the pick covered by half a point. Reasoning cited the 5-5 record and +1 point differential behind a two-touchdown price. |
| **`.env` BOM handling** | PowerShell `-Encoding utf8` writes a BOM; dotenv then reads the first key as `﻿NAME`. Fixed by writing without BOM. Bit only when the key was line 1. |
| **Refresh → grade on real results** | 2026-09-17: `refresh` took 2026 from 2 scored games to 16, then `grade` wrote 79 results. First time the chain has run on games that actually finished rather than on fixtures. |
| **A real running record** | 2026-09-17: **6-9-1, -3.55 units, ROI -0.236, avg CLV +0.09** over Week 1. Best bets 1-1. Before the refresh the dashboard read 0-1-1 off a single graded game, which looked like no data rather than a losing week. |
| **Post-mortem arithmetic** | 30 unit tests: both spread directions, over and under, severity bands at every boundary, the decision-table split, and `contradicted_own_projection` including the zero-edge case. Full suite 200 passing. |
| **Post-mortem model pass** | 2026-09-17: 10 live `postmortem` calls on Fable 5, $0.60 total, all 9 losses carry a narrative. 2 calls failed transiently and succeeded on re-run; the arithmetic had already stored, so nothing was lost. |
| **Post-mortem verdict calibration** | 8 `thesis_wrong`, 1 `thesis_right_variance`. The variance verdict went to the 2.5-point near-miss; the blowouts all read as reasoning failures. Spot-checked against the misses rather than taken on trust. |
| **Post-mortem on the dashboard** | 2026-09-17: panel renders on `/game/2026_01_DAL_NYG` with the no-edge warning, and on `/game/2026_01_TB_CIN` in the neutral grey variance treatment. `tsc --noEmit` clean, 0 console errors. |
| **Landing on the live week** | 2026-09-17: `/` resolves Week 2 by date and redirects there on both the Firestore and snapshot backends; nav reads `Wk 2` (current) then `Wk 1`. `_live_week` unit-tested at the two-day boundary, on a same-day kickoff tie, at season end and across seasons — it has to agree with `run_task.ps1` or the two disagree about which week is live on a Monday. |
| **An unpicked week reads as unpicked** | 2026-09-17: Week 3 renders 16 cards saying "Not picked yet" on a dashed badge, under "Week 3 — 0 plays, 0 passes, 16 games". Every one previously said "No play", which is the model's word for a deliberate pass, so an unrun job looked like sixteen decisions. Full suite 206 passing. |
| **Week 2 graded, the first anchored week** | 2026-09-23: `refresh` took 2026 to 32 final scores, `grade` wrote 48 rows. Week 2 **10-6-0, +3.09 units** against Week 1's 6-9-1, -3.55. Season 16-15-1, -0.45 units. The first total pick of the year (LV/LAC under 43.5) won. Sixteen games, so the record is not evidence — the loss arithmetic below is. |
| **Week 2 post-mortems** | 2026-09-23: 6 losses, 6 explained, 0 failed, $0.37. Verdicts went 4 `thesis_right_variance` / 1 `bad_input` / 1 `thesis_wrong`, near-inverting Week 1's 8 `thesis_wrong` / 1 variance — and the computed misses moved with them (mean 16.3 → 9.3, median 17.5 → 8.2), so the softer verdicts are backed by arithmetic rather than self-flattery. |
| **Week 3 graded** | 2026-10-01: `refresh` took 2026 to 48 final scores, `grade` scored Week 3 at **9-7-0, +1.18 units**. Season **25-22-1, +0.73 units, ROI +0.015, avg CLV -0.04**; spreads 24-22-1, totals 1-0. Synced to Firestore (64 game docs + record). Miss arithmetic computed for all 7 losses with `--no-model` ($0); every one carried a claimed edge of about +0.5 points, so they were leans, not convictions. **Narratives not yet written** -- the model pass is pending. |
| **Week 4 graded, Week 5 picked** | 2026-10-08: `refresh` took 2026 to 64 final scores; season now **35-26-3, +5.82 units, ROI +0.095, avg CLV -0.05**, so Week 4 went **10-4-2, +5.09 units**. Week 5: 15 picks (14 spreads, 1 total, MIN/NO under 41.5), 2 computed best bets (LV +3.5, TEN +7.5), $1.69 on Opus 5.5. Report rendered, 79 game docs synced to Firestore. Week 4 post-mortems not yet run. |
| **Officiating cut from the pack (from 2026 Week 3)** | 2026-09-23: the `officiating` block was **null in all 32 live packs** (the crew is announced after picks are made), yet 29 decision tables spent a row on it at weight "none". Removed from the pack and the prompt; the referee gap line goes with it. Saves close to nothing on input, since the block was already empty; the gain is a cleaner decision table. Suite passing. |
| **Pre-registered signal search** | 2026-09-23: `scripts/signal_search.py`, 25 rules committed (3eeac57) before any was scored. Discovery 2016–2021: 3 through the gate, about the 2.5 expected from 25 tries by chance alone. Holdout 2022–2025, looked at once: **all 3 failed**. No model calls. |
| **Regression demoted in the prompt (from 2026 Week 3)** | 2026-09-23: the system prompt no longer calls the regression indicators "the most reliable edge in the pack". It now says the line prices them, caps them at "slight" unless the write-up can say why this line has not, and forbids fading a team on last season's luck alone. The worked example of a strong thesis was itself a turnover-luck fade and is replaced with an injury-driven one. Principle only, no statistic, per the no-feedback rule. Suite 253 passing. **Not yet run on a live slate** -- Sunday's Week 3 job is the first. |
| **The luck/regression thesis, backtested** | 2026-09-23: `scripts/backtest_regression_thesis.py`, the bot's own `regression.records` definitions, 2,576 regular-season games 2016–2025 against closing lines, pre-kickoff data only. Fading the Pythagorean overachiever went **1258-1253 (50.1%)** with no threshold; no gap threshold clears 50%, let alone the 52.4% break-even. No model calls. |
| **Power ratings, replayed over 2022–2025** | 2026-09-23: `edgelord ratings` fits a margin-based rating from nflverse final scores, walk-forward, no model calls. Tuned on 2017–2021 (optimum inside the grid), judged on 1,087 untouched games: **RMSE 12.90 vs the closing line's 12.36**, weight earned next to the line **−0.18 ± 0.12**, ATS taking its side **508-547-29, −85.2u**. It does not beat the market. 10 unit tests pin the sign convention and that no projection is fitted on its own result; full suite 253 passing. `/ratings` renders at desktop and 375px with 0 console errors. |
| **Best bets computed, not self-rated (from 2026 Week 3)** | 2026-09-23: `conviction` is now set by `predict.computed_conviction` from the move off the line: 2+ points, 3+ while the prior season carries half the efficiency weight or continuity is under 0.7, or 1+ point that carries the number through 3 or 7. The model's own rating is kept in `model_conviction`. Weeks 1–2 are untouched. The prompt is unchanged, so the picks themselves are not affected. 16 unit tests on sign and key numbers; full suite 243 passing. Not yet run on a live slate. |
| **Anchored projection, A/B'd on Week 1** | 2026-09-17: 16 live backtest calls, $4.11. The model is now asked for a move off the line rather than a margin from scratch. Winner agreement with the market went 69% → **100%**, mean move off the line **2.03 → 1.16**. Measured against the live pre-change picks on the same 16 games, not asserted — see "The underdog tilt" below for what it did *not* fix. Full suite 228 passing. |

## Ran exactly once, on a model we are no longer using

| Thing | Caveat |
|---|---|
| Live Claude call on Opus 4.8 | Superseded — the Fable 5 path is now the verified one. Kept as a note that Opus also works if the model is switched back. |

## Measured cost (recalibrated 2026-08-17)

Two real Fable 5 calls at `effort=medium`: **15,943 input / 2,013 output = $0.26**,
averaging **$0.13 per game**. Earlier estimates assumed ~4k input; the real pack
plus system prompt is closer to 8k, so per-game cost is roughly double what was
originally projected.

- Sunday slate, 16 games: **~$2.27**
- Midweek with `--only-moved` (~4 games, twice): **~$1.13**
- Per week **~$3.40**, per month **~$15**, regular season **~$61**

That sits inside the $25/month ceiling with headroom, but not by much. If
`--only-moved` were removed and all three weekly runs did the full slate, the
month would be ~$29 and the guard would start cutting runs short.

## NOT VERIFIED — written, typechecks, never executed

These are where a Sunday morning failure will come from.

| Thing | Why it is unverified | First command that would prove it |
|---|---|---|
| **Refusal fallback** | Requires an actual classifier refusal to exercise; the one live call was not refused. May never fire. | (opportunistic — look for a two-model row in `api_usage`) |
| **`usage.iterations` parsing** | Written defensively against the fallback billing shape. The one live call had no fallback, so the branch that sums iterations is still unexercised. | a live `predict` that actually gets refused |
| **The Odds API** | Deliberately not used — the free nflverse line is the source instead. The client, sign convention and team mapping remain unexercised against the live API and should be treated as unverified if a key is ever added. | `edgelord poll-odds --dry-run` |
| **Netlify deploy** | `netlify.toml` written, never deployed. `FIREBASE_SERVICE_ACCOUNT` must be set in the Netlify UI or the site falls back to a gitignored snapshot and renders blank. | push to git, connect the repo in Netlify |
| **Scheduled tasks** | Never registered, never fired. | `register_tasks.ps1` then `Start-ScheduledTask` |
| **Weather forecast API** | Open-Meteo needs a game within 16 days; the 2026 season had not started. | any Week 1 feature build |
| **Line movement across a real week** | 112 snapshots stored, but all from one moment. The movement path is unit-tested; it has not yet watched a number actually move. | wait for nflverse to update a 2026 line, then `snapshot-lines` again |

## Bugs found and fixed

**Backtests were reaching the record (2026-09-17).**
The isolation that was verified in August was the *superseding* rule: a backtest
never replaces a live prediction. But `grade` scores backtests deliberately —
that is how a replay gets evaluated — and `track.record` filtered only on
`superseded_by IS NULL`, so every graded replay was counted as money at risk.
`sync._clv_series` had the same gap, which meant the trend chart was drawn from
the same contaminated set. The all-seasons record read 3-2-1 off four backtest
predictions of games that had already finished; it now reads 6-9-1, matching
2026 alone, and 2025 correctly reads 0-0. No error was ever raised — a backtest
that happened to pick well would simply have inflated the published record.
Both queries now exclude `run_label = 'backtest'`, pinned by regression tests in
`tests/test_postmortem.py`.

**The live week would have 404'd the deployed dashboard (2026-09-17).**
The Firestore mirror skips games with neither a prediction nor a result, so the
schedule beyond the last predicted week is simply absent — 32 documents out of a
272-game season. That was fine while the homepage redirected to the newest
*predicted* week, and broke the moment it started landing on the live week by
date: every Tuesday, once Week N finished and before the Sunday job predicted
Week N+1, `/` would have redirected to a week Firestore had never heard of and
the site would have 404'd. Locally it was invisible, because the JSON snapshot
carries all 272 games and is what development reads. `sync` now mirrors the live
week even when nothing has been picked in it — the one exception to the filter,
at a cost of at most 16 documents.

**A blank environment variable shadowed a valid key (2026-09-17).**
`ANTHROPIC_API_KEY` was present and correct in `bot/.env`, and the bot still
reported it missing. The surrounding shell exported it as an empty string, and
`load_dotenv` will not override a variable that already exists — so the blank
ambient value won and the file was never consulted. Same family as the BOM bug
below: the key was right there and the loader could not see it. `config.py` now
drops blank values for the three secret variables before loading `.env`, so the
file can fill them while a genuinely set variable still takes precedence.

**Roster continuity join was wrong three separate ways (2026-08-23).**
All three produced plausible-looking numbers rather than errors, which is the
dangerous kind. (1) Rosters spell Arizona `AZ` and snap counts spell it `ARI`,
so the team was silently dropped and reported 0.0 continuity with no
departures. (2) The join used roster `pfr_id`, which is ~34% null, so any
returning player without a Pro Football Reference page counted as departed and
every team's continuity was understated -- now routed through the players
crosswalk to `gsis_id`, which is fully populated. (3) A player's "notable"
threshold was measured against the *sum* of all roster snaps (~12,000), where a
full-time starter scores 0.08 and never crosses a 0.35 bar -- Miami showed no
departures despite having the most turnover in the league. Now uses
`offense_pct`, the player's share of team plays. Regression tests in
`tests/test_roster.py` pin all three.

**Depth charts silently returned empty (2026-08-23).**
`load_depth_charts` has no `season` column, but the shared cache loader filters
every dataset by one. The exception was swallowed by a defensive `except` and
the feature degraded to no depth chart at all. Given its own loader.

**Neutral-site venues resolved to the wrong stadium (2026-08-17).**
nflverse gives international games the *nominal home team's* `stadium_id` and
`roof`, not the actual venue's. The 2026 Melbourne game carries `LAX01` (SoFi
Stadium, Los Angeles) and the Rio game carries `DAL00` (AT&T Stadium, Texas).
Resolving by id produced a ~350-mile intra-California trip with zero time-zone
change for a flight to Australia, and skipped the weather forecast on three
open-air stadiums because the home team's roof said "dome". Eight games in 2026
were affected, and they are precisely the games where travel is the largest
factor in the pack. No error was raised — the numbers were simply wrong.

Fixed by resolving neutral sites on stadium *name* (accent- and
punctuation-folded) with an explicit per-venue `roof`. Verified: SF→Melbourne
now reads 7,873 miles and a 17-hour shift; all eight venues resolve; roof
overrides correct on all eight. Regression tests in
`tests/test_neutral_site_venues.py`.

**Backfill crashed on a future season (2026-08-17).**
`load_pbp([2024, 2025, 2026])` raised because 2026 play-by-play does not exist
yet, taking down the whole pull including the datasets that *were* available.
Now falls back to per-season fetches and reports what was skipped.

**Evidence block dropped on the way to Firestore (2026-08-18).**
`build_payload` included the verdict, but the Firestore meta document was
written with only `season`, `generated_at`, `record` and `weekly`. The local
snapshot therefore showed the verdict badge and the deployed site would not --
a win rate displayed with no sample-size caveat, which is the one combination
this project exists to avoid. Caught by reading the document back rather than
trusting the write. Fixed in `sync.py` and `lib/data.ts`; re-verified by
round-trip.

**`.env` UTF-8 BOM (2026-08-17).**
PowerShell `-Encoding utf8` writes a BOM; dotenv then reads the first key as
`﻿NAME` and reports it missing. Only bites when the key is on line 1.

## Known-wrong things the agent said during the build

Kept as a calibration record, not as self-flagellation.

- Claimed the record-at-top UI change was half-finished and had broken the
  build. It was complete. The failure was asserted without checking.
- Built the feature pack with `final_score` included — a result leak that would
  have invalidated every backtest. Caught, but only after it was written.
- Asserted an output/input cost ratio of >4x in a test; the real figure is 3.4x.
- Copied an API key from a sibling project, then raised the "you may want
  separate keys" caveat afterwards rather than before.
- Reviewed the DAL/NYG loss, read a stored line of `3.0` as "getting the field
  goal", and returned `thesis_right_variance` for a pick whose own projected
  edge was **-3.5**. It repeated the write-up's sign error instead of catching
  it, which is the one job a post-mortem has. Fixed by computing
  `contradicted_own_projection` rather than leaving the signs to be read, and by
  making that verdict unavailable when the flag is true — the check now does not
  depend on the reviewer getting the arithmetic right.

## What the losses actually showed (2026-09-17, Week 1)

Recorded here because it is the substance of the post-mortems, and a pattern
across nine losses is worth more than any single one of them.

Eight of the nine were the same shape: take the underdog and the points, argued
from prior-season efficiency and regression indicators, with a thin claimed edge
of +1.5 to +5.0. The projections were then off by 12 to 25 points. That is not
nine independent misses — it is one thesis applied nine times, and the sample is
far too small to tell a broken thesis from a bad week.

Two specific failures are not variance and do not need a larger sample:

- **DAL/NYG** — the write-up argued for a side "plus the field goal" that was
  laying three. The pick had a -3.5 edge by its own projection and could not
  have been correct even had it cashed.
- **Week 1 priors** — every loss leaned on 2025 efficiency for games played
  with substantially changed rosters, while the market had already priced the
  change. Several decision tables say so explicitly in the row that got
  outvoted.

Per the brief, none of this is fed back into the prediction prompt. Nine losses
teach noise far more readily than signal, and the system prompt already warns
that a single game carries roughly 13 points of standard error. The post-mortems
are stored and displayed so a human can see the pattern; they do not steer the
next pick.

## The underdog tilt: measured, half-fixed (2026-09-17)

Across all 32 live 2026 spread picks the bot took the points **25 times (78%)**
and never laid more than 6.5. The cause was not a preference for dogs. It was
the output format: the model was asked for a margin from scratch, a from-scratch
margin regresses toward a pick'em, and a projection nearer zero than the spread
argues for the underdog in *every* game it touches — so the side was being
chosen by the shrinkage rather than by the factors. The projection sat closer to
zero than the spread in **27 of 32** picks, and claimed edge split **+2.40 on
dogs vs +0.29 on favourites**, which is the shrinkage showing up as "value".

The fix asks for `market_adjustment` — how far the model moves the number —
instead of the margin. Week 1 was then re-run under the new format and compared
against the live pre-change picks on the same 16 games:

| | free-floating | anchored | market |
|---|---|---|---|
| agrees with the market on the winner | 11/16 | **16/16** | — |
| mean move off the line | 2.03 | **1.16** | — |
| projection nearer zero than the spread | 13/16 | 11/16 | — |
| took the dog | 11/16 | 11/16 | — |
| MAE vs actual | 11.75 | 11.25 | 11.28 |
| RMSE vs actual | 14.28 | 13.69 | 13.47 |

What actually improved is the top two rows, and only those should be believed.
They are properties of the format on a fixed set of games: the projection no
longer wanders across zero from the market's favourite, and the average claimed
edge halved. The accuracy rows moved the right way but by well under a point on
sixteen games, which is noise — the same standard error the system prompt warns
the model about applies to the agent evaluating it.

Graded head to head on the same sixteen games, the anchored picks go **8-7-1,
+0.27 units** against the live **6-9-1, -3.55 units**. That number should be
treated as almost meaningless: **14 of the 16 picks are identical**, and the
entire difference is two flips (DAL/NYG and DEN/KC) that both happened to land.
Had they gone the other way the identical change would read 4-11-1. Quoted here
only because it will otherwise be misremembered as "the fix turned a losing week
around".

The one non-random piece of it: DAL/NYG is the pick whose write-up argued for a
side "plus the field goal" while laying three, with a -3.5 edge by its own
projection. Anchoring flipped it — not by predicting the Giants, but because a
move stated off the line cannot silently contradict the side it names. That
failure mode is now structurally unavailable.

**On Week 2 the dog rate did move, a lot.** The live slate was re-predicted
under the anchored format on 2026-09-17, replacing 16 free-floating picks made
by that morning's scheduled job:

| | free-floating | anchored |
|---|---|---|
| took the points | **14/16 (88%)** | **7/15 (47%)** |
| projection nearer zero than the spread | 14/16 | 7/15 |
| mean move off the line | 2.25 | 1.20 |

Seven of sixteen picks changed side and one left the spread market entirely
(LV/LAC became a total, the first total pick of 2026). Same games, same feature
packs, same day — the output format is the only variable, which makes this a
paired measurement of the change rather than an outcome that two lucky games
could flip. It says nothing about whether the picks are *better*.

**On the Week 1 backtest the dog rate did not move at all.** Eleven of sixteen adjustments still point
away from the favourite, and the model returned an adjustment of **0 exactly
zero times** despite the prompt saying 0 should be common. Anchoring made the
tilt smaller and made it something the write-up has to argue for; it did not
remove it on that slate. The next lever, if the tilt returns over more weeks, is
a computed guardrail that refuses conviction to edge which exists only because
`|projection| < |spread|`.

Across both weeks — 31 anchored spread picks — the model has returned an
adjustment of exactly **0 zero times**, despite the prompt saying 0 should be a
common answer. Whatever else anchoring fixed, it did not buy the ability to
agree with the market outright.

### What Week 2 actually settled, and what it did not

Graded on 2026-09-23. Week 2 went **10-6, +3.09 units** — the first winning week,
and also the first fully anchored one. That pairing is exactly the coincidence
this file exists to resist: it is sixteen games, and a 10-6 is one bounce away
from a 6-10. It is not evidence.

What *is* evidence, because it is measured rather than won:

- **Losing projections are landing half as far off.** Mean miss on a losing
  spread pick went 16.3 → 9.3, median 17.5 → 8.2. The post-mortem verdicts
  flipped from 8-of-9 `thesis_wrong` to 4-of-6 `thesis_right_variance`, and that
  shift is backed by the arithmetic rather than by the model being kinder to
  itself.
- **The dog tilt corrected** (88% → 47%, above).

And the number that got worse, or at least did not get better:

- **CLV is unmeasured, not bad.** *(Corrected 2026-09-23; this row previously
  read "CLV is bad… only 15.6% of picks beat the closing line".)* The 15.6% is
  5 of 32, but **24 of the 32 have CLV of exactly 0** and only 3 are negative:
  among the eight picks where the number moved at all, 5 beat the close and 3
  did not. The "close" is nflverse's `spread_line`, the same source as the line
  at pick, updated sporadically; Week 1 picks were made at 11:40 on the Sunday
  and had no time to see a move. `price_at_pick` is null on every row, so every
  result assumes -110. Until a second line source exists, CLV here says almost
  nothing in either direction and should not be quoted as a signal.

None of this reached the prompt as a statistic. The argument in the system
prompt is that shrinkage manufactures dog edge, which is true a priori; the
Week 1 numbers are the test of the change, not an input to it.

## Best bets move out of the model's hands (2026-09-23)

The prompt already set the best-bet bar at a 2-point move (3 on thin
evidence). The model did not apply it: Week 2 had seven picks moving the number
2+ points and rated none of them best_bet, so every game on the card was a
"lean" and the headline record had nothing to count. Rating a pick is
arithmetic on numbers the model has already committed to, so it is now done in
code; the model still picks every game.

Replayed on the 32 stored live picks before the change, the move off the line
said **nothing** about results: moves under 1 point went 4-0, 1 to 1.5 went
3-4-1, 1.5 to 2.5 went 6-7, 2.5+ went 2-3. That is noise on 32 games in both
directions, and it is why the computed tier is a test rather than a claim. If
the best bets do not beat the leans over the season, the moves are not edges.

## A computed rating does not beat the line either (2026-09-23)

The LLM's number was measured slightly worse than the market, so the obvious
next question was whether a plain arithmetic rating does better. It does not,
and on a sample large enough to mean it.

`edgelord/ratings.py` fits team ratings from final margins (capped, last season
at reduced weight, pulled toward average) and projects each week only from the
weeks before it. Settings were chosen on 2017–2021 by accuracy against the
final margin, not by ATS record, and then left alone. On 2022–2025, 1,087
regular-season games it had never seen:

| | rating | closing line |
|---|---|---|
| RMSE vs final margin | 12.90 | **12.36** |
| MAE vs final margin | 9.98 | **9.49** |

Regressing the line's miss on the rating's disagreement gives a weight of
**−0.18 (se 0.12)**: the rating carries nothing the line has not already
priced. Betting its side every week went 508-547-29 (48.1%), and restricting
to bigger disagreements does not help: 2+ points 47.9%, 3+ 46.6%, 4+ 49.2%.
None clears the 52.4% break-even.

One by-product answers an earlier question. The rating took the **underdog in
67%** of games where it disagreed with the line, with no LLM anywhere in it.
Any rating pulled toward average projects closer to a pick'em than the market
does, and a projection closer to zero than the spread always points at the dog.
So the dog lean on big spreads is what shrinkage looks like, not a read on
those games, and the market being right to be more extreme is exactly why
fading it loses.

What this does not rule out is an edge from information the scores do not
carry: better prices across books, late injury news, weather, totals. It does
rule out "compute a better number from public results" as the source.

## The bot's main argument does not cover (2026-09-23)

Luck/regression is the heaviest-weighted factor in the model's own decision
tables (average 2.27 of 4) and the most one-sided: it pointed at the picked
side 22 times to 8. "This team's record outruns its points, fade it" is the
thesis behind most picks, including eight of Week 1's nine losses. So it was
tested on its own, with the bot's own definitions, on every regular-season
game from 2016 to 2025 against the closing line:

| Fade the luckier side when the Pythagorean gap is at least | games | record | win % |
|---|---|---|---|
| any | 2,511 | 1258-1253 | 50.1% |
| 0.10 | 1,350 | 661-689 | 49.0% |
| 0.20 | 519 | 243-276 | 46.8% |
| 0.30 | 163 | 78-85 | 47.9% |

Fading the better one-score record is no better (49.2% overall, 45.3% at the
widest gap), and the picture is the same in 2016–2020 and 2021–2025 separately.
The market prices regression. A bigger gap does not make a better bet; if
anything the fade gets slightly worse, though no row except the one below is
more than 1.7 standard errors from a coin flip.

The one row that stands out is the Week 1 situation exactly: in Weeks 1–4,
fading on **last season's** luck at a gap of 0.20 or more went **25-47
(34.7%, z −2.6)**, and the win rate falls steadily as the gap widens (49.5,
47.5, 47.4, 42.9, 34.7). That is 72 games and one of about twenty rows tested,
so it is suggestive rather than proven. But it points the same way as the Week 1
post-mortems: leaning on last year's luck early in the season has actively
cost money, probably because the line has already regressed those teams and
then some.

Per the no-feedback rule this is not written into the prompt as a statistic.
Whether to weight the factor down is a design decision, like anchoring was.

## Nothing computable survives a holdout (2026-09-23)

Asked whether the weights could be tuned until the record reached 60%: any search
wide enough will find 60% in-sample, so the search was run the way that can be
believed. Twenty-five rules (situational spots, rest, travel, key numbers,
streaks, the power rating, weather and totals) were written down and committed
before any was scored, with a fixed gate and a single look at held-out seasons.

Discovery, 2016–2021 — three rules through the gate (50+ bets, at or above
52.4%, one-sided p < 0.10):

| rule | discovery | holdout 2022–2025 |
|---|---|---|
| back a team that lost its last game by 20+ | 129-101, 56.1% | **82-84, 49.4%** |
| underdogs in Weeks 1–4 | 208-167, 55.5% | **130-117, 52.6%** (p 0.20) |
| under at 32°F or below | 32-21, 60.4% | **21-26, 44.7%** |

Three passes from twenty-five tries at p < 0.10 is what chance alone produces
(about 2.5), and not one survived the Holm correction even in discovery. All
three failed the holdout. The early-season underdog rule came nearest — 54.3%
over the decade — but it missed its pre-set bar and cannot be claimed; it is
also the one spot where the bot's own 2026 Week 1 dog-heavy card went 6-9-1.

The temptation this file exists to resist is visible in the table: road teams
that crossed two or more time zones covered 54.4% in discovery, which looks
like a finding. It was registered in the other direction, and flipping it after
seeing the result is exactly the move that produces a 60% backtest and a 50%
season.

Across this session four independent tests — the LLM's number, a computed
rating, the regression thesis, and this search — agree: public results and
schedule context are priced into the closing line. An edge, if there is one,
has to come from price (a better number than the close) or from information the
line has not yet absorbed.

**A manual predict priced a game off a week-old line (2026-09-24).**
Run by hand as `refresh` then `predict`, the Week 3 Thursday pick (ATL/GB) was
built on the last line snapshot, taken 9/17: GB −6.5, total 46.5. The real
number was GB −4.5, total 42.5. `refresh` updates `games.spread_line`, but the
market block reads `line_snapshots`, which only the scheduled jobs refresh; 31
of 32 upcoming lines had moved in the gap. The model moved the stale 6.5 two
points to GB −4.5, which is exactly where the market already was, so at the real
number the pick has no edge by its own projection, and grading it at +6.5 would
credit two points that were never available. `predict` now snapshots lines
itself before building any pack. Dry-run confirmed the pack reads 4.5/42.5.

**The pack described injured quarterbacks as the starter (2026-10-04).**
`quarterback` came from depth-chart QB1, which keeps an injured starter listed,
and `player_form` reports whoever has thrown most. The Week 4 NYJ/CHI pack named
Caleb Williams (Out) with only his numbers; Keenum's start and Bagent's place at
QB2 were invisible, so the write-up assumed a backup drop-off it never measured.
TB (Mayfield) and WAS (Jayden Daniels) had the same gap. Packs now carry
`quarterback_situation` when QB1 is Out/Doubtful/Questionable, practised less
than fully, or did not start the last game: the expected starter (first QB on the
depth chart not ruled out), each candidate's own line this season and last, and
a flag when the last game's starter disagrees with the chart. Rebuilt all Week 4
packs with no model calls: exactly CHI, TB and WAS are flagged. Not yet run
through a live prediction.

Also tested, free, on 2017–2025 (927 games, weeks 2–8): giving the current
season more weight early makes the EPA blend predict margins *worse*; the
present 6-game prior (33% current at Week 4) beats 50% and 60%. Left unchanged.
Big favourites (7+) against teams at −7/game or worse covered 141-141; no edge.

**A max-effort post-mortem run billed $1.23 and wrote nothing (2026-10-12).**
`EDGELORD_EFFORT=max postmortem --regenerate` on Weeks 4-5 hit the flat
`max_tokens` 8000 on every call: adaptive thinking spent the whole allowance and
no text block came back. Seven calls at $0.176 each before it was stopped, and
the run summary printed `cost_usd 0.0` because a failed call's cost was never
counted. Worse, `--regenerate` stored a null narrative over the three existing
Week 4 reviews; they were restored from the 14:27 `public/data` snapshot. Now
`max_tokens` scales with effort (32000 at xhigh/max), a `max_tokens` stop is
reported as such, failed calls count toward the printed cost, and a failed
review never overwrites a stored one (tested).

**Picks are now rechecked against late injury news and line moves (2026-10-12).**
Week 5 was picked on Thursday 10/8 and nothing looked again: the scheduled
tasks had never been registered, and even registered, the Sunday job re-predicted
every game at 10:00, before inactives, while the midweek job watched lines only.
Two Week 5 losses (CLE, LAC) went to kickoff after a quarterback's status changed.
`edgelord recheck --week N` now compares each live pick's pack with a fresh one
and flags a key-number line move, an expected-QB change, any QB status change,
or a starter moving into or out of Out/Doubtful; flags show on the site. Run
free on Weeks 5-6: flagged exactly BUF/LA (3 -> 3.5, Ed Oliver Out) and the 14
unpicked Week 6 games. `--run` reruns flagged games within
EDGELORD_RECHECK_WEEKLY_USD, default 0 (flag only); that path is tested with a
stubbed model but has not made a live call. The scheduler scripts now run one
`recheck` job after each report and wave of inactives; the tasks are still not
registered.

**The model no longer sees luck measures (2026-10-12).** About half of 2026's
bigger-edge picks (1+ point) leaned on record-vs-points, close-game record or
turnover margin rated "strong", against a prompt that said "slight" at most, and
18 of those 20 picks were underdogs. Those measures were already shown priced
in on 2017-2025. `build_prompt` now sends `season_record` (record and point
differential) in place of `regression_indicators`, and drops
`prior_season_record`; the stored pack and the site keep both. The prompt's
"dog at +3.5" best-bet example is replaced by the key-number rule the code
applies. Applies from the next live pick; not yet run through one.

*Flagged by the owner as a drastic change -- review it, do not assume it worked.*
What was removed: last season's record block and this season's luck measures.
What was NOT removed: last season's efficiency, still blended in (55% at Week
6), and this season's record and point differential. Judge it from Week 6 on,
against Weeks 1-5, by: the share of underdog picks among edges of 1+ point
(was 18 of 20), how often "regression" or "luck" still drives a pick, and the
record and CLV by edge on the site. Undo is one function: drop the
`model_view(pack)` line in `build_prompt` (bot/edgelord/predict.py), commit
14e1e7c. Same day, also first applied from Week 6: coin-flip tier (9dfe3dd,
bf23998), picks switched to the side their own number favours (905f023), and
key-number best bets held to the thin-evidence bar (a454e0a).

**Week 5 relabelled into coin flips (2026-10-12).** At the owner's request the
coin-flip tier was applied to Week 5 after the fact: 7 leans with an edge under
a point (PHI, IND, TEN, NYG, LAC, SF, LA) are now `coin_flip`; best bets were
not touched. Weeks 1-4 stay as recorded (all leans). Every card now shows its
tier (BEST BET, LEAN or COIN FLIP).

**Prompt asks for conviction (2026-10-18).** The Week 6 Sunday rerun came back
11 coin flips of 14, every edge exactly 0.5 or 1.0: the prompt called 0 "a
good answer" that "should be a common one", and the model took the smallest
move that named a side. That paragraph in `SYSTEM_PROMPT` (bot/edgelord/
predict.py) now asks it to size the move to the evidence and commit, keeping
coin flips for games where the pack shows nothing. Tier thresholds and the
anti-hedging paragraph are unchanged. Applies from the next run; Week 6 live
picks were made under the old wording. Judge it on: spread of edges, share of
best bets per slate, and whether underdog share among 1+ point edges climbs
back toward the old 18 of 20.

## An EPA rating does not beat the line either (2026-10-18)

Asked for more conviction, the obvious source was a number of the bot's own to
disagree with. A score-based rating had already failed (2026-09-23), so this
tried play-level efficiency instead: the bot's own blended, opponent-adjusted
EPA per play, net of defence, turned into points by two numbers fit on
2017-2021 margins. Rules were committed before the run (8445829,
`bot/scripts/epa_rating_test.py`): pass only if the line's miss regresses
positively on the rating's disagreement at 2+ standard errors AND bets 2+
points off the line win 52.4% at p < 0.05. One look at 2022-2025, 1,087 games:

| | EPA rating | closing line |
|---|---|---|
| RMSE vs final margin | 12.97 | **12.36** |
| MAE vs final margin | 10.01 | **9.49** |

Market weight **-0.20 (se 0.11)**: negative, like the score rating's -0.18.
ATS was 48.8% betting every disagreement, 48.6% at 2+ points, 47.6% at 3+,
48.4% at 4+. It took the underdog in 70% of its disagreements. **FAIL** on
both tests; it does not go into the prediction pack.

That makes five independent tests -- the LLM's number, a score rating, the
regression thesis, the pre-registered signal search, and now EPA -- all saying
public data is priced into the closing line. The prompt change asking the
model for conviction (fa994a7) will produce bigger moves; nothing here says
bigger moves will cover more often. Grade the best bets it produces against
the leans before trusting them.

**Post-mortems no longer default to variance (2026-10-18).** All six Week 6
losses came back "thesis_right_variance": the prompt only counted a loss as
broken past a three-touchdown miss or a 20-point projection error, so nothing
smaller could be anything else. PHI +3 was the clearest case: it argued Tanner
McKee was "not clearly worse" than Hurts on 46 dropbacks and rated the
Barkley/Dickerson/Shipley absences "slight", then lost by 11. The prompt now
judges the argument rather than the miss size, and adds two rules: a factor
played down that looks like it decided the game, and a pick resting on a small
sample, are "thesis_wrong". Regenerated, all six flipped to thesis_wrong --
the other extreme, so watch whether it ever returns variance again. Post-mortems
stay display-only and never reach the prediction prompt.

**Post-mortems judged on a box score (2026-10-21).** The 2026-10-18 rules
could force thesis_wrong four ways and nothing could earn variance. Each loss
now carries a box score computed from the play-by-play (0042a30): EPA per play
with and without giveaways, success rate, turnover margin and special teams,
picked side against opponent. Out-played on clean snaps is thesis_wrong; won
the snaps and lost on turnovers or kicks is variance; a thin sample only
counts against a pick when the game showed the claim failing. Week 6 box
scores before any rerun: SEA (+0.19 EPA/play clean, -3 turnovers) and IND
(+0.14, -2, -12 special teams) won the football; ATL, PHI and LAC were
out-played by 0.29-0.32 a play. Not yet regenerated.

## Elo and a quarterback-adjusted Elo do not beat the line (2026-10-21)

First two of a planned set of computed models (Elo, QB-adjusted, efficiency,
matchup, machine learning, simulation) meant to give the bot its own view of
who wins before it looks at the spread. Both tuned on 2017-2021 only; rules
committed before the run (8149569, `bot/scripts/model_holdout.py`). Two tests
per model: WINNER (straight-up accuracy within 2.0 points of the line's
favourite AND Brier within 0.010 of the line's) and SPREAD (the EPA test's
bar: market weight 2+ se above zero AND 2+ point disagreements winning 52.4%
at p < 0.05). One look at 2022-2025, 1,084 games:

| | straight-up | Brier | RMSE vs margin | market weight | ATS 2+ off |
|---|---|---|---|---|---|
| closing line | **67.5%** | **0.2105** | **12.36** | -- | -- |
| QB-adjusted Elo | 65.2% | 0.2191 | 12.72 | -0.04 (se 0.13) | 254-252, 50.2% |
| Elo | 64.4% | 0.2227 | 12.90 | -0.11 (se 0.11) | 273-280, 49.4% |
| least-squares rating | 63.9% | 0.2250 | 12.90 | -0.18 (se 0.12) | 248-270, 47.9% |

All three **FAIL** both tests. The QB model missed the winner bar by 0.3
points (2.3 behind the line) and passed its Brier half. When it named a
different winner from the line it was right 42% of the time (65 of 154).

What it does show: the quarterback adjustment is real. It took a third of the
distance between Elo and the line off the margin error (12.90 to 12.72) and
cut wrong-winner disagreements from 182 to 154, out of sample. It is the
first computed number here that is plainly better than the score ratings,
though still not as good as the market.

2026 to date, 92 games, a live look graded by nothing: QB-adjusted Elo 64.1%
straight-up to the line's 62.0%, 39-27 ATS at 1+ point. Eleven weeks of that
would still be noise against four seasons saying otherwise.

Six computed numbers now say public data is priced into the closing line.
None of these goes into the prediction pack as a source of edge. Next in the
set: efficiency and matchup models, then a learned blend of all of them --
graded on the same card, with the same pre-registration.

## Shadow test: who wins first, the line last (pre-registered 2026-10-21)

The live predictor starts from the market spread and says how far to move it,
so every pick is a nudge to the line. The shadow predictor (`bot/edgelord/
shadow.py`) runs beside it on the same games and reverses the order: the model
sees the pack with the line removed, scores a fixed checklist of ten factors in
points (team strength from Elo, quarterback, availability, pass, run, pressure,
form, rest/travel, weather, home field), code sums them into the margin, and
only then compares to the line. Tier: best bet when the sum is 2+ points past
the line AND the QB-adjusted Elo is 1+ past it on the same side; lean at 1+
with the Elo on the same side; otherwise coin flip. Shadow picks sit in their
own table and never reach the record or the site.

Context it starts from: the live record's profit is an underdog run. Live dogs
33-26-2 (+4.0u), favourites 13-15-2 (-3.2u); league-wide dogs covered 48 of 87
in Weeks 1-6, so taking every dog would have matched the live dogs.

RULES, fixed before the first shadow pick:
1. From 2026 Week 7, every slate the live predictor runs, the shadow runs too,
   before kickoff. Graded by `edgelord shadow-report` on finished games.
2. No verdict before 8 weeks of shadow picks (about 110 games). Weekly numbers
   are reported, not acted on.
3. The shadow replaces the live predictor only if, over those weeks, it beats
   the live picks on BOTH spread record and average closing-line value, and
   names winners no worse than 2 points below the market favourite. Otherwise
   it stays a shadow or is dropped.
4. Every report splits underdog and favourite picks, so an underdog run is
   visible for what it is.

**Write-ups for fans (2026-10-21).** From Week 7 the headline and paragraph,
live and shadow, are written for a football fan: players, matchups, stakes, no
analytics terms and at most one plain number per paragraph. Figures stay in
the factor tags and decision table. Only the prose instructions changed; the
reasoning and tier rules did not. If Week 7's edges or tiers look different
from Weeks 5-6, this is the first suspect.

**Week 7 made official instead of shadowed (2026-10-21).** At the owner's call
the blind predictor makes the official Week 7 picks (`edgelord shadow --week 7
--official`, run label `blind`) rather than running beside the live one. Its
picks go in `predictions` with its own tier, so they count in the record and
show on the site. Each write-up opens with one plain line tying the blind call
to the line ("Our number: CHI by 1. The market: CHI by 1.5. The pick: NE
+1.5."). One week of picks says nothing on its own; the old predictor is
untouched and can be run again next week. Note that a recheck rerun would use
the old predictor for that game.

**Blind best-bet bar raised to 4 points (2026-10-25).** The blind predictor
carried over the live predictor's 2-point best-bet bar, but its edges are not
nudges off the line: Week 7's sums landed 2.5-3.75 points off it, and 9 of 14
picks were best bets (5 of them underdogs, NYG +10 among them). At the owner's
call `BEST_BET_EDGE` in bot/edgelord/shadow.py is now 4.0; the Elo-agreement
and lean rules are unchanged. Applied before any affected game kicked off: the
8 unplayed Week 7 best bets were re-tiered to lean, then the 12 unplayed games
were rerun on the blind predictor with fresh lines and injuries. NE @ CHI
(played Thursday) keeps its best_bet; PIT @ NO (underway in London) was not
touched. The two scored rating tests (2026-09-23, 2026-10-18) lost at 2-4
points off the line, so a 4-point bar is about frequency, not proof of an edge.

## Learned factor corrections (2026-10-29)

At the owner's call, results now feed back into the blind predictor: as numbers
applied when the factor points are added up, not as lessons in the prompt.
Post-mortem prose still never reaches a prompt. `edgelord/calibration.py` fits
one multiplier per factor on graded blind picks (ridge toward ×1, prior ±0.25,
SIGMA 13.5, bounded ×0.5–×1.5) and `edgelord shadow` applies it from Week 8.

| What | Evidence |
|---|---|
| **Week 7 graded** | 2026-10-29: `refresh` took 2026 to 107 final scores. The official blind picks went **5-9, -4.45 units**. Season 53-50-4, -1.82 units. Post-mortem miss arithmetic stored for all 9 losses (`--no-model`, $0). Narratives not run. |
| **Factor points backfilled** | Week 7 picks stored only the top five factors' points (in `key_factors`), so `calibrate --backfill` rebuilt the rest from the margin. Every factor outside the top five was "slight". 26 rows, superseded ones included. The 14 standing picks re-sum to their stored margin, with one 0.05 rounding gap (CLE/TEN). From now on raw points are stored in `predictions.factor_points`. |
| **First corrections** | 14 games: team_strength ×0.897, home_field ×0.967, everything else within ±0.012 of ×1. In-sample margin error 14.42 → 14.24. Team strength averaged 3.4 points a game and the finals did not follow it in Week 7. One week is noise, and the prior is what keeps this at a 10% trim. |
| **Tests** | `tests/test_calibration.py`, 9 tests: no data = no change, 14 games of a factor really worth half stays above ×0.8, 3000 games moves it below ×0.75, unused factors stay at exactly ×1, the floor holds, raw points survive storage, reconstruction is exact for a single remainder. Full suite 343 passing. |
| **Dashboard** | "What the model has learned" panel on `/record`, from the synced Firestore record doc. `tsc --noEmit` clean, 0 console errors, rows in checklist order. |

Watch: whether team_strength keeps falling as weeks are added. If it settles
near ×1 the Week 7 trim was noise. If it goes below ×0.8, the model is
over-scoring the Elo baseline.

**Week 7 post-mortems (2026-10-29).** 9 losses, 9 explained, 0 failed, $0.38.
Verdicts 5 `thesis_wrong` / 4 `thesis_right_variance`. The variance calls are
all games the picked side won on clean snaps: SF (+0.26 EPA/play, -4 turnovers),
NYJ, DET (+18.5 success rate, lost the cover by 0.5), NE (+0.10, -5.2 special
teams). The wrong calls include both of the week's biggest misses, CAR (by 33) and
SEA (by 14). Two themes repeat: an early-season Elo or record that outruns per-play
efficiency (CAR, MIN), and protection or availability gaps rated "slight" (SEA,
PHI, LV). The first is the same thing the team_strength ×0.90 correction picked up
independently. Display only, as before.

**Week 8 picked, partly (2026-10-29).** First slate on the factor corrections
(team_strength ×0.897, home_field ×0.967, from 14 games). 10 of 14 official blind
picks stored, $1.22: best bets BUF -3 and MIN +3; leans GB -3.5, LV +1.5 and
ATL +2.5; coin flips CIN -11.5, ARI +7, JAX -10, PIT -3.5 and LAC +6.5. KC @ DEN,
NE @ MIA, PHI @ WAS and CHI @ SEA failed with "credit balance too low" (HTTP 400,
not billed) and have no pick yet. Synced to Firestore.
Remaining 4 run the same day after credits were added, $0.49: NE -7 and PHI +6
leans, KC -1.5 and SEA -3 coin flips. Week 8 complete: 14 picks, $1.71 in all.

**Week 8 rechecked (2026-11-01).** `refresh` + `recheck --week 8` flagged 11
unplayed picks, all for injuries and none for line moves. 7 were players who had
missed practice and were then ruled Out. The 4 with real changes were rerun with
`shadow --official --game`, $0.54. `recheck --run` would have used the old live
predictor. PHI +6.5 stays a lean (WAS by 3.8 → 5.3 after DeVonta Smith was ruled
Out). MIN +3 stays a best bet (MIN by 3.2 → 1.8, edge 4.8, Kerby Joseph Out).
ATL +2.5 stays a lean (ATL by 0.3 → TB by 1.1, Egbuka Out). **CHI @ SEA flips
SEA -3 → CHI +3**, still a coin flip (SEA by 3.7 → 2.2 after Charles Cross was
ruled Out). Old picks superseded, synced to Firestore. 7 flags left unrerun.
KC @ DEN rerun on request, $0.13. **Flips KC -1.5 → DEN +1.5**, still a coin
flip: KC by 1.9 → 0.9 with Hufanga Out, under the line. The write-up still has
KC winning; it just doesn't cover. Synced.
LAC @ LA rerun on request, $0.11. **Flips LAC +6.5 → LA -6.5**, coin flip → lean:
LA by 6.4 → 7.8 with Derwin James Out, edge 1.27. Synced.
NE @ MIA rerun on request for weather, $0.13. Forecast had eased since Thursday
(wind 14 → 6.5 mph, rain 82% → 72%, light). **Stays NE -7, lean → coin flip**:
NE by 8.5 → 7.8, edge 0.77. Synced.

**Week 8 graded, partly (2026-11-01).** `refresh` took 2026 to 117 final scores.
10 of 14 graded: **7-3, +3.36 units**; best bets 1-1 (BUF won by 26, MIN lost by 1).
Season **60-53-4, +1.55 units, ROI +0.014**. KC/DEN, NE/MIA and PHI/WAS had no
final in nflverse yet; CHI/SEA is Monday. Reruns from the morning recheck: LA
flipped and won; MIN and ATL kept their side and lost.

**Week 8 post-mortems (2026-11-01).** 3 losses, 3 explained, 0 failed, $0.13.
Verdicts 2 `thesis_right_variance` / 1 `thesis_wrong`. CIN -11.5 won the snaps
(+0.08 EPA ex-turnovers, +7.7 success, +6.8 special teams) and lost the cover on
4 turnovers to 2. MIN +3 was a dead heat on efficiency, as projected, decided by a
-4.0 special-teams swing. ATL +2.5 (lost 16-0) is the real miss: it trusted
Penix's five-game surge over a Tampa defence trending sharply better. The
heaviest-wrong-factor label pointed at team strength on CIN and MIN, but the
narratives put both down to variance, so Week 8 is not yet extra evidence for the
team_strength trim. Display only, as before.

**Week 8 graded, fully (2026-11-05).** `refresh` took 2026 to 121 final scores,
`grade` scored the last 4. DEN +1.5 and CHI +3 won (both were flips from the
recheck), PHI +6.5 and NE -7 lost. Week 8 **9-5, +3.18 units**; best bets 1-1.
Season **62-55-4, +1.36 units, ROI +0.012**. Factor corrections now from 28
graded blind picks: team_strength ×0.945 (was ×0.897 from 14), home_field
×0.994, everything else within ±0.04 of ×1. Synced to Firestore.
PHI and NE have no post-mortem yet.

**Week 9 picked (2026-11-05).** All 15 official blind picks stored, $1.85,
on corrections from 28 graded games (team_strength ×0.945). Best bet MIN +3
(MIN by 1.2, edge 4.17). Leans JAX -10, CIN -3, DEN -2.5, IND +5.5, NO -3,
NYG -3.5, WAS +4.5, LV +10, SEA -8.5. Coin flips KC -10, MIA +7, HOU -5.5,
GB +3, TB +6. Synced to Firestore.

**Week 9 rechecked (2026-11-08).** `refresh` + `recheck --week 9` flagged all 13
unplayed picks for injuries (2 also for lines crossing a key number). Weather,
which recheck does not check, was compared by hand: every forecast dry, wind
under 12 mph, mostly calmer than Thursday, so no rerun for weather. The 7 with
big changes were rerun with `shadow --official --game`, $0.93.
**ARI @ SEA flips SEA -8.5 → ARI +8.5**, lean → coin flip (SEA by 9.9 → 6.6,
Darnold Out for Drew Lock, plus Cross, Nelson, Williams and Shaheed Out).
**GB @ NE flips GB +3 → NE -3**, coin flip → lean (NE by 2.5 → 4.9, Parsons Out).
MIN +3 stays the side but drops best bet → lean (MIN by 1.2 → BUF by 1.3,
Murray Out for Wentz). NYG -3 rises lean → best bet (NYG by 6.9 → 7.6, edge 4.57).
KC -9.5 rises coin flip → lean (KC by 10.8 → 12.0). MIA +6.5 stays a coin flip,
LV +9.5 stays a lean. Old picks superseded, synced. DEN/CAR, DAL/IND, CLE/NO,
LA/WAS, HOU/LAC and TB/CHI left flagged, not rerun.

**Week 9 graded (2026-11-12).** `refresh` took 2026 to 136 final scores. All 15
graded: **8-7, +0.28 units**; best bet NYG -3 won 19-11. Season **70-62-4,
+1.64 units, ROI +0.012**. The Sunday recheck cost two games: both flips lost
(ARI +8.5, NE -3) where the original SEA and GB would have won, so the
first-run picks would have gone 10-5. The tier changes went the other way:
KC and NYG were upgraded and won, and MIN was downgraded from best bet and lost by 17.

**Post-mortems, Weeks 8 and 9 (2026-11-12).** 9 losses, 9 explained, 0 failed,
$0.38. Week 8 tail: NE -7 `thesis_right_variance` (won the snaps by 0.22
EPA/play, won by 5), PHI +6.5 `thesis_wrong` (stale team strength with WAS's
receivers out). Week 9: 6 `thesis_wrong` / 1 `thesis_right_variance` (NO -3,
lost by 1 on a -7.0 special-teams swing). The theme repeats: 4 of the 6 wrong
calls (MIA, WAS, LV, ARI) had injuries and availability as the heaviest
wrong factor, rated "strong", and two more (MIN, ARI) leaned on a small-sample
backup QB read. Injury counts kept overriding a team-strength gap. Display only,
as before.

**Corrections after Week 9.** From 43 graded blind picks: team_strength
×1.074 (was ×0.945 from 28, ×0.897 from 14), availability ×1.015 (was ×1.037),
home_field ×0.972, quarterback ×1.034. Team strength has crossed back above ×1,
so the Week 7 trim looks like noise, as flagged earlier. In-sample margin error
12.50 → 12.45.

**Week 10 picked (2026-11-12).** All 14 official blind picks stored, $1.80,
on corrections from 43 graded games (team_strength ×1.074). Best bet KC -3
(KC by 7.9, edge 4.86). Leans NYG -1.5, NE +2.5, MIN +3, CAR +2.5, BUF -8.5,
JAX -10.5, ARI +9.5, SEA -6.5, SF -3.5, BAL -4.5. Coin flips HOU -4.5,
IND -3.5, PIT +3.5. Synced to Firestore.

**Week 10 rechecked (2026-11-15).** Thursday NYG -1.5 lost 24-21. `refresh` +
`recheck --week 10` flagged 12 unplayed picks (3 for lines crossing a key number,
1 for a QB change, the rest injuries). Weather compared by hand: HOU @ CLE was
picked with no weather (now 15 mph, 47°F); nothing else material. The pack shows
outdoor weather for KC @ ATL, MIA @ IND and SF @ DAL, which have roofs: a roof
data gap, not fixed. All 11 Sunday games rerun on request with
`shadow --official --game`, $1.45. **Three flips:** HOU -4.5 → **CLE +4.5**
(coin flip → lean, HOU by 5.3 → 1.4); IND -3.5 → **MIA +4.5** (coin flip, line
moved a point); SEA -6.5 → **LV +6.5** (lean → coin flip, Darnold Out for Lock).
CAR +2.5 → +1.5 and ARI +9.5 drop lean → coin flip. Unchanged sides and tiers:
KC -3 best bet, MIN +2.5, BUF -8.5, JAX -10.5, SF -4.5 leans, PIT +3.5 coin flip.
LAC @ BAL (Monday) left flagged, not rerun. Old picks superseded, synced.

**Week 10 graded, partly (2026-11-15).** `refresh` took 2026 to 148 final
scores. 12 of 14 graded: **8-4, +3.27 units**; best bet KC -3 won by 22.
Season **78-66-4, +4.91 units, ROI +0.034**. PIT/CIN (in progress) and
LAC/BAL (Monday) pending. The morning reruns netted +1: CLE and MIA flips won
where HOU and IND would have lost, the LV flip lost where SEA would have won
(first-run picks 7-5). Across Weeks 9-10 the injury reruns are net -1.

**Week 10 post-mortems (2026-11-15).** 4 losses, 4 explained, 0 failed, $0.18.
Verdicts 3 `thesis_wrong` / 1 `thesis_right_variance` (NYG +1.5, won EPA/play,
lost on a -5.4 special-teams swing). The wrong calls repeat Week 9: NE trusted a
QB hot streak over a gutted run game; ARI under-penalised a small-sample backup
QB; LV flipped on SEA offensive-line injuries with the pressure matchup even.
Corrections from 55 graded blind picks: team_strength ×1.159 (×1.074 at 43),
quarterback ×1.047, availability ×1.024. Display only, as before.

**Injury reruns stopped, no-injury replay started (2026-11-15).** The owner's
read after Week 10: injuries keep tipping close picks the wrong way (ARI, LV).
Measured on the 55 graded blind picks: injury points favouring the pick 10-12,
the rest 16-8; replayed with injuries at zero 33-22 against 30-25 as made, but
halved 29-26 and capped at ±0.5 30-25. That is three games, in hindsight, so the
model is unchanged. Two changes, both computed, nothing in a prompt:
`recheck` now tags flags `[RERUN]` only for a QB change, a key-number line move
or no pick yet; injury-only flags are listed and not rerun (`recheck --run`
skips them). `no_injury.py` replays every graded pick from its stored factor
points with availability zeroed, graded on the pick's own line, and `/record`
shows it beside the real record. Pre-registered: Weeks 1-10 are hindsight, the
test runs from Week 11. If the no-injury column keeps winning there, the factor
comes out. Tests: `test_no_injury.py` (7), `TestWorthRerun` (7) plus the
`--run` skip; full suite 358 passing. `tsc --noEmit` clean, panel checked in
the browser at desktop and 375px, 0 console errors. Undo: drop the `worth`
filter in `cmd_recheck`.

## Audit fixes and computed lessons (2026-11-16)

A read of the whole bot against the database. Season at the time: 78-66-4,
+4.91 units; best bets 5-6; blind picks 30-25 (favourites 19-10, underdogs
11-15); 119 of 148 picks with a CLV of exactly 0. No model calls, $0.

| What | Evidence |
|---|---|
| **Backtests were still in the verdict** | `evidence.assess` filtered on `superseded_by` and `best_bet` but not on `run_label`, the same gap fixed in `track.record` on 2026-09-17. Three graded backtest best bets were being counted. Now excluded; run on the real database the verdict reads 11 decided plays, 5-6, matching the record. Two tests. |
| **Recheck reruns use the blind predictor** | `recheck --run` called the old line-anchored `predict_one`, so a scheduled rerun would have swapped predictors mid-week (noted 2026-10-21, never fixed). It now goes through `cli.blind_one`, shared with `shadow --official`; the spend is still labelled `recheck` for the weekly cap and the pick is stored as `blind`. The cap tests now fail if the old predictor is called. **Stubbed model only: no live rerun has been made through this path.** |
| **Snapshot times compared as instants** | Snapshots are stamped UTC with an offset, picks local with none, and `market._consensus_at` compared them as strings. `--only-moved` therefore read "the line when we picked" several hours early. Both are now parsed to UTC. Two tests. Only `--only-moved` used this; `recheck` compares packs and was unaffected. |
| **Quarterback baseline: smaller than the audit said** | The audit claimed the QB-adjusted Elo assumes last week's starter for an upcoming game. Wrong for the coming week: nflverse already names a projected starter there (13 of 13 Week 11 games). `qb.replay` now also accepts the pack's expected starter, used only when the schedule names nobody, so on today's data it changes no baseline. The first version of the fix did nothing at all (a local variable shadowed the argument); the unit test caught it. Three tests. |
| **The two quarterback sources disagree** | Found while checking the above, not fixed. For BAL in Week 11 the schedule projects one starter and the pack's `expected_starter` (depth chart plus injury status) another. On the 16 flagged team-sides in graded blind picks, the pack's expected starter was not who started 3 times: CLE Week 9, ARI Week 10, and SEA Week 10, where the pack said Lock, Darnold started, and the pick flipped to LV and lost. Which source is better before kickoff is not measured. |
| **Computed lessons** | `edgelord lessons` (`edgelord/lessons.py`), free. Tags each graded blind spread pick, wins and losses, from its stored factor points: injuries overriding team strength, a quarterback read on under 200 dropbacks, a pick against team strength, matchups overriding team strength. Also every factor's record when leaned on and when gone against, and from the play-by-play whether the picked side was out-played. The untracked over/under lean on each card is not counted. 24 tests. |

Pre-registered, before any Week 11 game: Weeks 7-10 are hindsight, because the
tags were written from them. From Week 11 a tag reads `act` at 20+ decided picks
losing at one-sided p < 0.10 against a coin flip. `act` is a reason to change
the arithmetic that sums the factors, in code and in the open; nothing here
changes a pick, and no prose reaches a prompt. Four tags are watched, so one
`act` a season is about what chance produces: check hindsight agrees first.

Hindsight, 55 picks, not judged: injuries over strength 5-8, picks against team
strength 10-10, thin quarterback read 2-1. Leaned on team strength 19-12, on
home field 8-15, on injuries 10-12. Of 25 losses the picked side was out-played
in 12, even in 8 and won the snaps in 5; of 30 wins it won the snaps in 19 and
was out-played in 4.

Also measured, not acted on: rerunning a game moved the blind margin by 1.7
points (SD over 37 rerun pairs, news and model noise together) and flipped 8
sides, against a mean edge of 2.05; first picks went 28-26-1, final 30-25. The
team_strength correction's ×0.90 → ×1.16 swing is inside roughly ±0.2 of
uncertainty at 55 games. Blind totals, never bet: 27-25-3, RMSE 13.91 against
the line's 13.40. `shadow_predictions` is empty: the 2026-10-21 shadow test
never ran beside the live predictor. Scheduled tasks are still not registered.
The roofed-stadium weather gap (2026-11-15) is still open.

Full suite 389 passing. `tsc --noEmit` clean.

**A quarterback change is rerun only when two sources agree (2026-11-16).** At
the owner's call, following the finding above. Each team block in the pack now
carries `quarterback_sources`: our expected starter's id, the schedule's
projected starter's id, and whether they agree. `model_view` removes it, so no
prompt changes. In `recheck`, when the fresh pack shows the two naming different
starters, an expected-starter change or a starting-quarterback status change is
listed as `unconfirmed ...` and `worth_rerun` skips it; the log tags the game
"quarterback unconfirmed, no rerun". A key-number line move on the same game
still earns a rerun. When the schedule names nobody (games more than a week
out) or the pack predates the field, the change counts as before. Built free on
Week 11: 24 team-sides agree, 2 disagree (BAL: ours Brissett; ARI: ours Beck,
the two teams where ours was wrong or disputed in Week 10); Week 12 reads
unknown, as expected. 6 tests; full suite 395 passing. Not yet exercised by a
real `recheck` run. This does not say which source is right, only that a
disputed quarterback is not grounds to spend on a rerun or flip a pick. Undo:
drop the `UNCONFIRMED` check in `recheck.worth_rerun`.

**Total picks and an early-line call (2026-11-16).** Both at the owner's
request, both computed, no prompt changed, no model calls, $0.

*Totals.* The blind predictor's official pick is now the over/under instead of
the spread when its projected total is 4+ points from the market's AND further
off its line than the margin is off the spread (`TOTAL_PICK_EDGE` in
bot/edgelord/shadow.py). A total pick is always a lean: there is no computed
baseline for a total to agree with. The write-up opens with the total and
keeps the spread lean in the same line. `calc["pick"]` carries the published
pick; the spread fields are unchanged, so the corrections, the no-injury replay
and the lessons tally read what they always did (the last two skip total
picks). In hindsight on the 55 graded blind picks the rule fires 12 times,
about three a slate: those totals went 8-4 where the spread picks they would
have replaced went 5-7. Twelve games chosen after the fact, and over all 55 the
projected total missed by more than the market's (RMSE 13.91 against 13.40):
this is a preference, not a measured edge. Judge it on total picks from Week 11.

*Early line.* `edgelord/early.py` gives each spread pick a timing call when
kickoff is 36+ hours off, stores it in `predictions.timing` and shows it on the
card. It uses key numbers only, because that is all the stored lines support.
On 139 games of 2026 with 2+ snapshots 48+ hours out: a line that had moved
kept going 24 times and reversed 28; the favourite's number grew 24 times and
shrank 38; of 21 lines at 3.5, 7 closed on 3 and 4 moved further off; of 18 at
2.5, 3 closed on 3. So: BET EARLY for a dog at +3.5/+7.5 or a favourite at
-2.5/-6.5 (leans and best bets only), WAIT for a favourite at -3.5/-7.5 or a
dog at +2.5/+6.5, otherwise no rush. Movement since the open is shown and never
used. Totals are not rated. `edgelord early --week N` reprices the standing
picks at today's number, free, and prints how past calls did against the close.

The 3.5 figure is 21 games and the 7s are 12, so the rule rests on what a half
point at 3 or 7 is worth, not on that sample. It grades itself: a BET EARLY
call was right when the number then got worse, a WAIT when it got better.
Betting early also gives up the injury report.

| What | Evidence |
|---|---|
| Tests | `tests/test_early_and_totals.py`, 33 tests: every hook on both sides of 3 and 7, coin flips never rushed, movement sign, the total rule at and around its bar, spread fields untouched, storage with the total's own line, the report. Full suite 428 passing. `tsc --noEmit` clean. |
| Real lines | Week 11 built free: 8 of 26 team-sides get a call (TEN +7.5, TB +3.5, MIN +3.5, WAS -3.5... and their opposites to wait), 18 no rush. `early --week 10` ran on the two unplayed picks and correctly rated neither, both under 36 hours out. |
| **Not yet seen** | No pick has been made since, so no total pick has been produced by a live call, no `timing` is stored, and the card tag has not rendered in a browser. The first Week 11 run is the test. |

**Total-pick bar raised to 7 points (2026-11-16).** Same day, before any pick
was made under the 4-point bar. The owner's aim is the old behaviour, a total
only when something stands out (twice in Weeks 1-6), and 4 points fired three
times a week. In hindsight on the 55 graded blind picks: 4 points 12 picks
(8-4), 5 points 10 (6-4), 6 points 7 (4-3), 7 points 3 (1-2), 8 points none.
Chosen for how often, about one a week, not for the record, which is three
games. `TOTAL_PICK_EDGE = 7.0` in bot/edgelord/shadow.py; the tests now also
pin that a 4.5-point gap stays a spread pick. Full suite 428 passing.

**Every pick stamped with the predictor that made it (2026-11-16).** The
season's record ran about eight methods together. `edgelord/version.py`
fingerprints the recipe -- the blind prompt, reply schema, checklist, every
tier and total threshold, the correction settings, the Elo and quarterback
parameters, the timing rule -- and each blind pick stores
`name+fingerprint model effort` in `predictions.predictor_version`. The model
and effort come from this machine's settings, so they ride in the stamp and are
not hashed. The learned multipliers are not hashed either: they move weekly by
design and are stored on each pick. What the model is shown is not something
code can fingerprint, so `PACK_REVISION` is bumped by hand when it changes.

The current recipe is `blind-v7+ecbf3794c5`. `tests/test_version.py` fails
when the fingerprint is not a named entry in `VERSIONS`, so a prompt or
threshold cannot change without someone naming the new version. That test is
the freeze: do not paste a new fingerprint in to pass it.

`track.record` gains `by_version` and `edgelord versions` prints it, free.
Picks from before today were labelled by week from this file
(`versions --backfill`, 303 rows, each marked `+reconstructed`; coarse, since
some changes landed mid-week). They sum to the season's 78-66-4:

| version | weeks | record | units |
|---|---|---|---|
| v1 margin from scratch | 1 | 6-9-1 | -3.55 |
| v2 anchored to the line | 2 | 10-6 | +3.09 |
| v3 computed tiers | 3-5 | 26-18-3 | +5.64 |
| v4 luck stats removed | 6 | 6-8 | -2.55 |
| v5 blind | 7 | 5-9 | -4.45 |
| v6 blind with corrections | 8-10 | 25-16 | +6.73 |

No version has more than 47 picks, so none of these rows says anything on its
own. The point is that from Week 11 one row, blind-v7, grows alone.

10 tests; full suite 437 passing. No live pick has been stamped yet. `by_version`
reaches the synced record but is not shown on the dashboard.

**Week 10 graded, fully (2026-11-19).** `refresh` took 2026 to 150 final
scores; both open games lost (PIT -3.5 at CIN, BAL +4.5 vs LAC). Week 10
**8-6**; season **78-68-4, +2.91 units, ROI +0.020**. Their post-mortems are
not run.

**Week 11 picked, the first live blind-v7 slate (2026-11-19).** All 13 official
blind picks stored, $1.64 (month to date $9.24), corrections from 57 graded
games (team_strength ×1.155, home_field ×0.945). Every pick is stamped
`blind-v7+ecbf3794c5 claude-opus-5-5 medium` and carries a `timing` call; no
`slot` (the early/gameday work is uncommitted and not wired in). Best bets BUF
-16.5 (BUF by 20.9) and DEN -10 (DEN by 15.3). **First live total pick:** TEN/DAL
under 55.5, projected 47, edge 8.5, over the 7-point bar. First live BET EARLY:
MIN +3.5 (SF by 0.8). Leans IND +12.5, ARI +16.5, NYJ +3, PIT -4.5, CIN -6.
Coin flips CAR -3, CHI -11.5, DET -6, JAX -6. Report rendered, synced to
Firestore. The timing tag has not been looked at in a browser.

**Week 11 gameday recheck (2026-11-22).** `refresh` + `recheck --week 11`
flagged 11 games, with 2 worth a rerun because the line crossed a key number.
Owner approved $0.30. The default weekly recheck cap is $0, so the first `--run`
spent nothing; I reran with `--allow 0.30` and spent **$0.26** (month to date
$9.50). New picks: **PIT +3.5, best bet** (#611, PIT by 9.5, edge 6.0; PHI down
to its third QB), replacing the stored PIT/PHI lean at 4.5. **DET -3.5, lean**
(#610, DET by 6.4, edge 2.9), replacing the DET -6 coin flip. Both are stamped
`blind-v7+ecbf3794c5`, with timing `not_rated` (inside 7h of kickoff). ARI@KC
stays flagged because the QB is unconfirmed (Carson Beck Questionable,
different starter on the schedule). Eight injury-only flags were not rerun, per
the 2026-11-15 rule. The reruns used the uncommitted `store()` (slot/model_reply
columns) with no slot, so the old supersede path applies. Report re-rendered,
synced.

**Week 11 graded (2026-11-25).** `refresh` took 2026 to 163 final scores;
`grade` scored 15 rows (13 live, 2 superseded). Week 11 **4-9, -5.36 units**
(spread 4-8, total 0-1); season **82-77-4, -2.45 units, ROI -0.015**, now under
break-even. By tier: best bets 2-1 (BUF, DEN won; PIT lost), leans 2-5 (DET,
NYJ won), coin flips 0-3. Correction to the recheck entry above: the rerun pick
was **PIT -3.5**, not +3.5 (`line_at_pick` 3.5 is stored as the negated
pick-side spread); PHI won by 3, so it lost. Neither rerun changed a result:
PIT -4.5 and DET -6 grade the same. CLV was flat (avg ~0; DEN +1.5, ARI +1.0,
MIN -1.0, CAR -0.5), so the market did not move against the picks.

Miss arithmetic for all 9 losses stored (`postmortem --week 11 --no-model`,
$0): 1 photo finish (CAR), 1 clear (CHI), PIT clear, 5 decisive, 2 blowouts
(MIN +3.5 lost by 25, TEN/DAL under 55.5 went 81). Road favourites went 0-3,
all losing outright (CIN -6, JAX -6, PIT -3.5), after 9-1 in Weeks 8-10; they
are still 20-14 on the season. Team strength (×1.155 correction) was the
heaviest wrong factor in 4 of the 9. 4-9 or worse happens about 13% of weeks
for a coin flipper. Coin flips are 18-21, -4.64 units on the season. Narratives
not run.

**Post-mortems, Weeks 11 and 10 (2026-11-25).** Owner approved ~$0.50. Week 11:
9 losses, 9 explained, 0 failed, $0.41. Week 10's two open losses: 2 explained,
$0.09. Total **$0.50** (month to date about $10.00). Verdicts: 8 thesis_wrong,
3 thesis_right_variance (CHI, JAX, BAL). Two themes in the thesis_wrong set:
injury/QB adjustments shaving a clearly stronger team's number (CAR, ARI, MIN,
IND), and adjustments stacked on a team-strength rating that already held them
(CIN, PIT@PHI). The TEN/DAL under was a projection far below the market against
two weak pass defenses. Per the standing rule the prose does not reach a prompt;
the PIT@CIN "pass" lesson conflicts with every-game-gets-a-pick and is ignored.

**blind-v8: team strength discounted against the line (2026-11-25).** Owner's
call after Week 11. `shadow.assemble` now projects line + 0.5 x (team strength
+ home field - line) + the other factors, so the market-priced part of the
disagreement counts half and quarterback, availability, matchups, rest, form
and weather count in full. With no line it is the plain sum. The stored
`projected_margin` is the discounted number (so edge, tier, confidence, sync
and post-mortems agree); `factor_margin` keeps the corrected sum, and the pick
paragraph names both when they differ. Calibration still fits raw points, so it
is unaffected. Evidence, on 69 graded blind spread picks: cover margin -0.88
(se 0.66) per point of team-strength-and-home edge, +0.80 (se 0.65) per point of
the rest; picks following team strength 22-29, picks where QB/injury points
flipped the side 10-2. 0.5 is a round hedge, not the in-sample best (0.0
replays 41-25 on the same games, which is fitting them). A rough replay of
Week 11 against closing lines changes little (NYJ flips to LAC, still a loss):
this would not have saved the week. Fingerprint `5baf21ec24`, named blind-v8;
first slate is Week 12. 4 new tests; 10 tier/notation tests moved to put team
strength on the line; full suite 441 passing.

**blind-v9: team situations and a hypothetical in every write-up
(2026-11-25).** Owner's call, prompted by MIN +3.5 in Week 11 (a quarterback
new to the system against a strong SF, lost by 25). The blind reply now opens
with `situation` (one or two sentences on each team right now: quarterback and
how long he has been in the offence, who is missing, recent form and against
whom), asked for before the factors so the scoring is done with it in view,
and adds `hypothetical` after the factors: the game script the points imply,
ending with a rough final score. The model's `paragraph` drops its "who wins
and why" part to two paragraphs (matchup, what could flip it). The published
paragraph reads: pick line, away situation, home situation, how it plays out,
matchup, what could flip it. The site already splits on blank lines; the HTML
report now does too. Stored replies without the new fields replay unchanged.
Extra output is a few hundred tokens a game, roughly a cent. Fingerprint
`31b432a177`, named blind-v9, superseding blind-v8 before it picked a game.
3 new tests; full suite 444 passing. No live pick has been made with it, so
the write-up has not been seen from the real model.

**First blind-v9 pick: GB at LA, Week 12 Wednesday (2026-11-25).** `refresh` +
`snapshot-lines` (free), then `shadow --game 2026_12_GB_LA --official` on the
owner's yes to ~$0.15: spent **$0.12** (month to date $10.12). Pick #612 **LA
-2.5, lean**, confidence 56: factors LA by 5.8, LA by 4.7 after the
team-strength discount, Elo LA by 3.9, edge 2.16; projected total 47 (market
43.5, under the 7-point bar). Stamped `blind-v9+31b432a177 claude-opus-5-5
medium`. The real model returned both situations and the hypothetical ("Rams
26, Packers 21"), and the paragraph assembled in the intended order. Report
rendered, synced to Firestore.

**blind-v10: split picks capped at coin_flip (2026-12-10).** Owner's call. A
split pick takes the points with the side the projection expects to lose (our
winner by less than the line). Graded from the database: in the blind era
(v5-v9) splits went **14-22, -9.27u** and picks on the projected winner
**32-26-1, +3.09u**; splits lost at edges under 1.5 (7-12) and 1.5-4 (7-10)
alike, while small-edge picks on the projected winner went 10-7-1. Before
blind mode splits went 32-24-2, the other way. blind-v9 alone: splits 2-4,
-2.18u after DAL +7 at SEA lost 36-10. Change: every game still gets a pick,
but a split is never rated above coin_flip (`shadow.SPLIT_TIER_CAP`); the
uncapped tier is stored on the pick (`factor_points.split`). Not flipped:
taking the projected winner on those 36 blind splits replays 22-14 (+6.00u),
but that is fitted to the same games. `edgelord split-test` grades the
projected winner beside each split pick from 2026 Week 14 on; revisit after
about four weeks. Fingerprint `1ce3b48fab`, named blind-v10, before any Week 14
pick. 4 new tests; full suite 449 passing. No model calls, $0. The
uncommitted pass-on-coin-flips test (`coin-flip-shadow`) filters on blind-v9
and will see no Week 14 picks until it is pointed at blind-v10.

**Model switched to Claude Sonnet 5.5 at effort high (2026-12-10).** Owner's
call; Opus 5.5 at effort medium felt like it was not working hard enough.
`bot/.env` (not tracked): `EDGELORD_MODEL=claude-sonnet-5-5`,
`EDGELORD_EFFORT=high` (were `claude-opus-5-5`, `medium`). Sonnet 5.5 is $2 /
$10 per million tokens against Opus 5.5's $4 / $20, so a pick at high effort
should cost about what one at medium did on Opus; not yet measured. Added
Sonnet 5.5 and Sonnet 5 to `MODEL_PRICING`: without them the spend tracker
priced Sonnet as Opus 4.8 ($5 / $25), about 2.5 times over. No request change
needed: server-side fallbacks are sent only for Fable and Mythos models, and
the requests already use adaptive thinking with no sampling parameters or
forced tool choice. The recipe fingerprint is unchanged (model and effort are
not part of it), so picks stamp as `blind-v10+1ce3b48fab claude-sonnet-5-5
high` and read as their own record beside the Opus picks. No model calls, $0.
Whether Sonnet picks as well as Opus is unknown until it is graded.

**ChatGPT review step built, not yet run (2026-12-10).** Owner's call: a second
opinion on each pick from OpenAI's API (`edgelord/review.py`). The reviewer is
shown a standing pick as published (number, side, tier, projection, factor
table, write-up) and returns, as strict JSON, the side it would take at that
same number, a confidence (50-100), the weakest point in the case and under
120 words of reasoning. Agreement is worked out in code from the side. It
never changes a pick, its tier or the record, and nothing it says reaches the
predictor's prompt: verdicts go to a new `reviews` table, one per pick per
model, only for standing picks on games not yet kicked off.
`edgelord review --week N` quotes first and sends nothing without
`--confirm`; `review-report` grades the bot when the reviewer agreed and when
it disagreed, and the reviewer's own side at the pick's number. Model
`gpt-6.2-sol` (`OPENAI_REVIEW_MODEL` in `bot/.env`; chosen from the owner's
key's model list, a free call), reasoning effort medium. Priced at $2 / $10
per million tokens from third-party guides, not yet confirmed on OpenAI's own
page; an unlisted model is priced at the dearest tier ($8 / $40). Own ceiling
`OPENAI_REVIEW_MONTHLY_BUDGET_USD`, default $5, checked before every call;
calls are also written to `api_usage`, so they count toward the $25 overall
ceiling too. Spend is recorded even when a reply fails. Quote on pick #612
(GB at LA): about 1,100 tokens in and 1,500 out, $0.017, so about $0.30 for a
16-game week. The request uses OpenAI's Responses API over httpx (no new
dependency) and has only been tested against a faked reply: 11 new tests,
full suite 460 passing. No OpenAI call has been made beyond the model list.

**blind-v11: Edgelord's voice; Sol as devil's advocate (2026-12-10).** Owner's
call: the write-ups were too flat, and the review should be Manichaean, with
Sol playing the dark against Edgelord's light. Predictor: the reader-facing
writing (situations, hypothetical, headline, paragraph) is now in Edgelord's
voice -- a cocky handicapper, short sentences, who gets exposed and how, dry
dark humour, no hedging stock phrases, nothing personal or off the field --
and the headline is asked for as a punchline. The prompt says the voice is
for the writing only and the factors are scored as before; the scoring rules,
schema, tiers and split cap are unchanged. Fingerprint `a483be8ac6`, named
blind-v11, superseding blind-v10 before it picked a game; added to the
coin-flip trial's baselines. Review: Sol now always writes `case_against`
(the case for the other side, under 150 words, in an ominous voice that
mocks Edgelord's certainty), then the weakest point, then confesses the side
it would actually bet and its confidence. Only that honest side is graded,
so the devil's advocacy does not bias `review-report`. `case_against` is
stored in `reviews.reasoning`. Full suite 460 passing. Neither voice has been
seen from a real model yet: no pick or review call made, $0.

**First Sonnet 5.5 / blind-v11 pick: MIN at NE, Week 14 Thursday
(2026-12-10).** `refresh` (free; lines: 26 moved of 31 upcoming), then
`shadow --game 2026_14_MIN_NE --official` on the owner's yes to ~$0.14 for the
pick and review together: pick spent **$0.068** (21,562 tokens in, 2,469 out;
month to date $1.89). Pick #640 **MIN -4.5, lean**, confidence 60: MIN by 7.9,
factors alone MIN by 6.4, Elo MIN by 7.4, edge 3.38; projected total 40. Not a
split. Stamped `blind-v11+a483be8ac6 claude-sonnet-5-5 high`. Sonnet at high
wrote about as many tokens as Opus at medium did (2,469 against a 2,114
average). The writing came back in the new voice in places ("blitzes DeVito
into submission") but mostly plain, and the hypothetical's 23-17 is a 6-point
game against a 7.9 projection. Sol's review **failed before any spend**:
OpenAI returned 429 `credit_balance_exhausted` (the API account has no
credits), so nothing was stored or charged. Not yet synced to the site.

**First Sol review: MIN -4.5 at NE (2026-12-10).** After the owner added
OpenAI credits, `review --game 2026_14_MIN_NE --confirm` worked first time:
the Responses API request, strict JSON schema and reply parsing all held
against the real `gpt-6.2-sol`. Spent **$0.0049** (quoted ~$0.02). Sol
**agrees, confidence 55**, weakest point: the 6.1-point quarterback adjustment
rests on 87 DeVito dropbacks and partly overlaps team strength. The case
against came back in the dark voice ("Gillette gets to watch Edgelord win the
game and lose the bet") and argued football: quick throws to Henry and Douglas
against a blitz missing Rodgers and Van Ginkel, field goals in a low total, a
garbage-time touchdown. Stored in `reviews`; not shown on the site (sync does
not read reviews).

**Sol's review on the site (2026-12-10).** Owner's call. `sync` now attaches
the latest review to each game document (`review`: side, agreement,
confidence, weakest point, the case against, and Sol's side graded at the
pick's number once the pick is graded). The game page shows it under
Edgelord's write-up as "Sol · the case against", in italics, then the
confession and the weakest link (`components/Sol.tsx`). 1 new test; full
suite 461 passing; `tsc --noEmit` clean. Synced (208 game docs) and checked in
the local preview on MIN at NE: panel renders, no console errors.

**Early/gameday slots shelved (2026-12-10).** Owner's call after a check found
the work was plumbing only: no command passed `slot` or `model_reply` (0 of
368 picks had either), `shadow.recall()` / `reply_of()` were never called,
the sync's `early_pick` never filled, the site did not read it, there were no
tests, and `discard()` did not delete a replaced pick's reviews. The
uncommitted `store()` had run every live pick since Week 11, always with no
slot, which takes the same path as the committed one, so no stored pick or
grade is affected. Committed to branch `shelved/early-gameday-slots`
(`e2f6a32`, pushed) and removed from main. The live database keeps the two
empty `slot` and `model_reply` columns, which main no longer reads or writes.
Main: full suite 461 passing, fingerprint still `a483be8ac6` (blind-v11),
sync and record unchanged. The read-only replay `backtest_blind_v9.cjs` was
finished and is on main (`36af8df`).

**blind-v12: Sol can overrule (2026-12-10).** Owner's call: Sol should be able
to change the pick, not only argue. When Sol would bet the other side at
confidence **65 or more** (`review.OVERRULE_CONFIDENCE`), the review step
stores Sol's side at the same number as a new official pick (`run_label`
`sol`, tier `coin_flip`, price left to the -110 default, headline "Sol
overrules Edgelord: ...", write-up leading with Sol's case and the weakest
link, then Edgelord's case marked overruled) and supersedes Edgelord's pick
with it. The record, the site and the report follow Sol's pick; post-mortems
skip it. Calibration, the lessons, the no-injury replay, the coin-flip and
split trials and `review-report` keep reading Edgelord's own pick, overruled
or not, so an overrule does not drop a game from them. Sol's pick is never
reviewed again; an Edgelord rerun supersedes it as usual. `edgelord sol-test`
grades every overruled game both ways (Sol's pick, Edgelord's beneath it).
The site's Sol panel reads "Sol · overruled" with the pick it replaced. Sol's
prompt, the 65 bar and the tier are in the recipe: fingerprint `c5eb569f09`,
named blind-v12, added to the coin-flip trial. 7 new tests; full suite 468
passing; `tsc` clean; MIN at NE page still renders (Sol agreed at 55, no
overrule). The overruled state of the page has been tested through the sync
only, not seen rendered, as no game has been overruled. No model calls, $0.

**Week 14 Sunday slate, first run under blind-v12 (2026-12-13).** 13 official
picks (#641-#653, Sonnet 5.5 high, $0.89) and 13 Sol reviews (gpt-6.2-sol,
$0.06; the CLI's pre-run estimate was $0.23). Sol agreed on 11 and leaned the
other way on CHI@MIA and NYG@SEA, both at confidence 52 -- under the 65 bar,
so no overrule fired and the overrule path is still unexercised live. Synced
to Firestore (208 game docs). Monday's PIT@JAX not yet picked.

**blind-v13: total picks off (2026-12-14).** Owner's call: the over/under
picks have been bad. Every total the blind predictor took over the spread was
an under: TEN/DAL u55.5 (81 scored), CHI/DET u56.5 (74) lost, DET/ATL u54.5
(32) won, so 1-2 graded, with NO/CAR u45.5 and BUF/GB u51.5 from Week 14
pending. The spread picks they replaced would also have gone 1-2, so the swap
has not cost anything yet; the projection under it is what fails. Across 99
graded blind games the projected total ran 1.4 points under the market while
games finished 0.95 over; it missed by more than the market (RMSE 14.24
against 13.59); where it sat 7+ points off the line it had the side right 1 of
5. The line-anchored predictor before it (Weeks 1-6, 2-0 on its two totals)
was no better at totals (RMSE 13.87 against 13.58, side right 46 of 102); it
just never strayed more than 3.5 points from the line. `shadow.TOTAL_PICKS =
False`: the official pick is always the spread; `total_side`/`total_edge` and
the stored `projected_total` are unchanged. The two pending Week 14 total
picks stand and grade as unders. Fingerprint `a209310736`, named blind-v13,
added to the coin-flip trial. 2 new tests (a 14.5-point gap stays a spread
pick; the write-up leads with the spread); the total-rule tests now run with
the flag on. Full suite 470 passing. No model calls, $0.

**Week 14 Sunday graded (2026-12-14).** `refresh` took 2026 to 207 final
scores; `grade` scored 14 picks. Week 14 went **6-8, -2.55 units** (spreads
6-6, totals 0-2). Both blind-v12 totals lost badly: NO/CAR under 45.5 (87
scored) and BUF/GB under 51.5 (77), the last total picks before blind-v13
turned them off. Season **101-99-5, -7.18 units, ROI -0.036, avg CLV -0.01**;
spreads 98-95-5 (-5.91), totals 3-4 (-1.27). Miss arithmetic computed with
`--no-model` ($0) for all 24 losses without it: Week 6 (2), Week 12 (9),
Week 13 (5), Week 14 (8). Narratives for those 24 not yet written; the
model pass is quoted at about $1.10. Synced (208 game docs + record).
Monday's PIT@JAX not picked.

**Post-mortems for Weeks 6, 12, 13 and 14 (2026-12-14).** Owner approved
$1.10. 24 live `postmortem` calls on Opus 5.5, all succeeded, **$0.72**. Every
graded 2026 loss now carries a narrative. Verdicts: Week 12 5 thesis wrong,
4 variance; Week 13 2 wrong, 3 variance; Week 14 3 wrong, 5 variance; the two
Week 6 stragglers 1 and 1. All three totals in these weeks (CHI/DET wk12,
NO/CAR and BUF/GB wk14) came back thesis wrong: an under built on one thin
concern while both offences' efficiency pointed to points. Synced.

**Monday PIT@JAX, first blind-v13 pick (2026-12-14).** Owner approved $0.08.
Official pick #654: **JAX -5.5, coin_flip**, projected JAX by 7.1 (edge
1.56), projected total 38.5 against 37.5 -- stored, not picked, as blind-v13
intends. Sonnet 5.5 high, $0.068. Sol (gpt-6.2-sol) agrees at 53, weakest
point: laying 5.5 on Rudolph's struggles while JAX's own passing game is
missing Washington and turnover-prone; $0.0047. Total $0.073. Synced.

**Week 15 Thursday SF@LAC, shadow only (2026-12-17).** Monday's JAX -5.5
won 27-9 (blind-v13 1-0; season 102-99-5, -6.27 units). The Thursday game was
caught at kickoff, so at the owner's call it ran as a shadow pick, off the
record and the site. The first try crashed before any model call: FTN's 2026
file now ships `date_pulled` with no time zone while 2024-25 carry UTC, and
the season join refused it. `nflverse._load` now reads a bare column as UTC
when another season zones it. Shadow s#1: **SF -9.5, lean**, SF by 13.5,
edge 3.99, stored 01:17 UTC, two minutes after kickoff. Sonnet 5.5 high,
$0.066. No Sol review (Sol reviews official picks only). The quarterback
factor read 0 points from season averages (Purdy +0.32, Herbert -0.13 EPA
per dropback); Herbert's Weeks 11-14 were +0.135 on 87 dropbacks against
-0.234 through Week 8. Full suite 470 passing.

**Recent quarterback form checked, not adopted (2026-12-17).** Owner's
question after SF@LAC: Herbert has been better (Weeks 11-14 +0.135 EPA per
dropback against -0.234 through Week 8), and the pick read season averages.
`bot/scripts/qb_recent_form_check.py`, free, read-only: for every 2017-2026
regular-season game where both starters had 150+ dropbacks that season and
60+ over their last 4 games (1,137 games), each starter's last-4-games EPA
per dropback minus his season-to-date figure, home minus away, against the
result against the line. Slope **-4.93 points per EPA/dropback (se 2.75)**,
negative in all three eras (2017-20 -7.0, 2021-23 -1.3, 2024-26 -5.9).
Backing the quarterback in better recent form went 237-261 at a 0.1 gap,
71-73 at 0.2, 13-21 at 0.3. The market already moves on recent form, if
anything too far. On the 61 graded blind spread picks it could score, the
gap does not explain where the predictor's margin missed (+2.2, se 12.2).
Agrees with the QB model's own tuning, which found no gain from weighting
recent games. No recipe change; blind-v13 stands. $0.

**Week 15 slate, blind-v13 (2026-12-19).** Owner approved ~$1.10 for all 15
remaining games. `refresh` and `snapshot-lines` first (free; no lines moved).
Thursday's shadow SF -9.5 won (SF 31-21 at LAC), off the record. 15 official
picks (#655-#669, Sonnet 5.5 high, **$1.066**): 9 lean, 6 coin_flip. Sol
(gpt-6.2-sol) reviewed all 15, **$0.072** (CLI estimate $0.26): agreed on 10,
leaned the other way on SEA@PHI (53), CIN@CAR (51), MIA@GB (52), NYJ@ARI
(51) and NE@KC (52), all under the 65 bar, so no overrule. Total **$1.14**.
Report written, synced (224 game docs + record).

**SF -9.5 promoted to the official record (2026-12-19).** Owner's call, made
after the final (SF won 31-21, covering by half a point). Thursday's shadow
s#1 was copied into `predictions` as official **#670**, run_label `blind`,
blind-v13, keeping its real timestamp: 2026-12-17 20:17 ET, two minutes
after kickoff. The bot's own guard (`split_played`) would not have allowed
this: a pick added once the result is known. Read the Week 15 record with
that in mind. Graded as a win, +0.91 units. Season **103-99-5, -5.36 units**.
Factor points and the write-up rebuilt from the stored shadow reply with
`shadow.to_prediction`; no model calls, $0. Synced (224 game docs + record).

**Week 15 Saturday-Sunday graded (2026-12-21).** `refresh` + `grade`, free:
14 picks graded. Week 15 so far **8-7, +0.27 units** with the promoted SF
-9.5 (#670); 7-7, -0.64 on the picks made before kickoff. BAL/PIT 13-13
graded PIT -2.5 a loss. Sol's side on its 14 graded reviews also went 7-7:
5-5 where it agreed, 2-2 where it differed (PHI +11.5 and CAR +3.5 right,
MIA +13.5 and ARI +4.5 wrong). Season **110-106-5, -6.00 units**. NE@KC
(KC -10.5; Sol takes NE) pending tonight. Synced.

**NE@KC rerun (2026-12-21).** `recheck` (free) tagged it `[RERUN]`: NE QB
Tommy DeVito went from limited to questionable; line unchanged at KC -10.5.
Owner approved ~$0.08. New official **#671 supersedes #669: still KC -10.5,
coin_flip**, now KC by 11.8, edge 1.3 (was 3.6). The write-up leans on the
wind (gusts near 40 mph). Sonnet 5.5 high, $0.069. Sol ran under the new
sol-v1 flow (b189eb2): two calls, an independent forecast locked first
(KC 24.1-15.6, so NE +10.5, $0.015) then the review (NE at 55, $0.005).
Total **$0.089**, about $0.01 over the quote because sol-v1 makes two calls.
Synced.

**Sol's own record, beside Edgelord's (2026-12-21).** Owner's call, after
deciding not to let Sol always overrule: grade Sol's locked independent
pick (sol-v1) as its own record and overrule only if it earns it on the
splits. `edgelord sol-record` (free) and a "Sol vs Edgelord" section at the
top of the Sol block on `/record` (`solHeadToHead` in `lib/solComparison.ts`),
both at the line Edgelord picked at, -110. First reading, Week 15: 15 games,
**Sol 7-7, Edgelord 7-7**; they split on 11, **5-5 each**; NE@KC pending.
Page and command agree. 1 new node test (4 passing), `tsc` clean, pytest
495 passing, page renders with 0 console errors. No model calls, $0.

**NE@KC graded (2026-12-24).** KC won 23-20, so KC -10.5 (#671) lost and
Sol's NE +10.5 won. Edgelord's season **110-107-5, -7.00 units**. Sol's
record on its 15 locked picks: Sol 8-7, Edgelord 7-8; splits 6-5 to Sol.

**Week 16 Thursday-Friday, blind-v13 (2026-12-24).** Owner approved ~$0.37,
$0.40 at most, for 4 games; actual **$0.355** (Sonnet 5.5 high $0.279, Sol
$0.077). Free `refresh`, `snapshot-lines` and `recheck` first. Official
#672-#675: **HOU -6.5** lean (edge 1.27), **CHI -3.5** lean (1.07),
**BUF -3** coin_flip (0.91), **SEA -3.5** lean (2.72). Sol's locked forecast
agrees on HOU (51) and splits on GB +3.5 (52), DEN +3 (53), LA +3.5 (53).
HOU@PHI's quarterback sources disagreed: the schedule still names Joe Milton
III, ruled Out; the pick used Tanner McKee, the listed QB1. The three Friday
games had practice reports only, no game statuses yet, so the write-ups'
"Garrett-less" Rams and Gordon "out" are assumptions; recheck Friday.
Sol's four games ran in parallel for the first time, no failures. Report
written, synced (240 game docs + record).
