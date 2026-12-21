import type { Game, Review } from "@/lib/types";
import { solHeadToHead, type Tally } from "@/lib/solComparison";

const RESULT_LABEL = { win: "would have won", loss: "would have lost", push: "push" } as const;
const OVERRULE_LABEL = { win: "won", loss: "lost", push: "push" } as const;

function pickLabel(game: Game, side: string) {
  const p = game.prediction;
  if (!p || p.line_at_pick == null || side === "pass") return side;
  if (p.pick_type === "total") return side + " " + p.line_at_pick;
  const points = p.pick_side === side ? -p.line_at_pick : p.line_at_pick;
  return side + " " + (points > 0 ? "+" : "") + points;
}

export function SolStages({ game }: { game: Game }) {
  const s = game.sol_v1;
  if (!s) return null;
  return <section className="sol">
    <h3 className="section">Sol v1 · independent forecast</h3>
    <p><strong>{game.away_team} {s.away} · {game.home_team} {s.home}</strong> · {pickLabel(game, s.side)} {s.blind_result}</p>
    <p>{s.reasoning}</p>
    <h3 className="section">Sol · after reviewing Edgelord</h3>
    {s.review_side ? <>
      <p><strong>{pickLabel(game, s.review_side)}</strong> · {s.review_side === s.side ? "Kept original side" : "Changed after review"} · Confidence {s.confidence} {s.review_result}</p>
      <p>{s.case_against}</p>
      <p className="note">Weakest point in Edgelord’s case · {s.weakest_point}</p>
    </> : <p>Review pending</p>}
    <p className="note">Only the independent forecast votes. Edgelord keeps the official pick.</p>
  </section>;
}

export function SolRecord({ games }: { games: Game[] }) {
  const rows = games.flatMap(g => g.sol_v1 ? [g.sol_v1] : []);
  if (!rows.length) return null;
  const paired = rows.filter(s => s.review_side && s.side !== "pass");
  const changed = paired.filter(s => s.side !== s.review_side);
  const helped = changed.filter(s => s.review_result === "win").length;
  const hurt = changed.filter(s => s.review_result === "loss").length;
  const h = solHeadToHead(games);
  const line = (who: string, t: Tally) => {
    const n = t.wins + t.losses;
    return <tr key={who}><td>{who}</td>
      <td>{t.wins}–{t.losses}{t.pushes ? `–${t.pushes}` : ""}</td>
      <td>{n ? (100 * t.wins / n).toFixed(1) + "%" : "—"}</td>
      <td>{t.units > 0 ? "+" : ""}{t.units.toFixed(2)}</td><td>{t.pending}</td></tr>;
  };
  const head = <thead><tr><th>Who</th><th>W–L</th><th>Win rate</th><th>Units</th><th>Pending</th></tr></thead>;
  return <>
    <h3 className="section">Sol vs Edgelord</h3>
    <p className="note">Sol’s own pick, locked before it sees Edgelord’s, graded as its own record at
      the line Edgelord picked at, −110. Edgelord keeps the official pick. Where the two split, one
      of them wins each game, so that row decides whether Sol should ever overrule.</p>
    <div className="lab-table"><table>{head}<tbody>
      {line("Sol", h.sol)}
      {line("Edgelord, same games", h.edgelord)}
    </tbody></table></div>
    <p className="note">Where they split · {h.splits} of {h.games} games</p>
    <div className="lab-table"><table>{head}<tbody>
      {line("Sol", h.solSplits)}
      {line("Edgelord", h.edgelordSplits)}
    </tbody></table></div>

    <h3 className="section">Sol v1 · independent vs reviewed</h3>
    <div className="lab-table"><table>
      <thead><tr><th>Stage</th><th>W–L–P</th><th>Win rate</th><th>Pending</th><th>Pass</th></tr></thead>
      <tbody>{(["blind_result", "review_result"] as const).map(key => {
        const blind = key === "blind_result";
        const picks = rows.filter(s => blind ? s.side !== "pass" : !!s.review_side);
        const w = picks.filter(s => s[key] === "win").length;
        const l = picks.filter(s => s[key] === "loss").length;
        const p = picks.filter(s => s[key] === "push").length;
        return <tr key={key}><td>{blind ? "Independent" : "After review"}</td>
          <td>{w}–{l}–{p}</td><td>{w+l ? (100*w/(w+l)).toFixed(1) + "%" : "—"}</td>
          <td>{picks.length-w-l-p}</td><td>{blind ? rows.length-picks.length : 0}</td></tr>;
      })}</tbody>
    </table></div>
    <p className="note">Sol changed sides on {changed.length} of {paired.length} paired picks. Changes helped {helped} times and hurt {hurt} times. Both stages use the same line. Earlier reviewer-only picks are excluded.</p>
  </>;
}

export function SolPanel({ review }: { review: Review }) {
  const overruled = Boolean(review.overruled);
  const verdict = overruled
    ? `Overruled Edgelord (${review.edgelord_side}): the pick is ${review.side}`
    : review.agrees
      ? `Confesses: Edgelord is right, ${review.side}`
      : `Confesses: would bet ${review.side}`;
  const labels = overruled ? OVERRULE_LABEL : RESULT_LABEL;

  return (
    <div className="sol">
      <h3 className="section">{overruled ? "Sol · overruled" : "Sol · the case against"}</h3>
      <p className="sub">
        Historical reviewer verdict. New Sol forecasts and reviews are tracked separately.
      </p>

      {!overruled && review.case_against && (
        <div className="case">
          {review.case_against.split(/\n\s*\n/).map((para, i) => (
            <p key={i}>{para.trim()}</p>
          ))}
        </div>
      )}

      <dl className="kv">
        <dt>Verdict</dt>
        <dd>
          <span className={`verdict ${overruled ? "overrule" : review.agrees ? "agree" : "disagree"}`}>
            {verdict}
          </span>
          {review.confidence != null && <span className="source"> · confidence {review.confidence}</span>}
        </dd>

        {review.weakest_point && (
          <>
            <dt>Weakest link</dt>
            <dd>{review.weakest_point}</dd>
          </>
        )}

        {review.result && (
          <>
            <dt>Sol&apos;s side</dt>
            <dd>
              <span className={`res ${review.result}`}>{labels[review.result]}</span>
            </dd>
          </>
        )}

        <dt>Model</dt>
        <dd>{review.model}</dd>
      </dl>
    </div>
  );
}
