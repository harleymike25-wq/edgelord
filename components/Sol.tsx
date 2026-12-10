import type { Review } from "@/lib/types";

const RESULT_LABEL = { win: "would have won", loss: "would have lost", push: "push" } as const;

/**
 * Sol's review: the case for the other side, in the voice of the dark, then
 * Sol's confession -- the side it would actually bet. Shown after Edgelord's
 * write-up because it argues against it. It never changes the pick.
 */
export function SolPanel({ review }: { review: Review }) {
  const verdict = review.agrees
    ? `Confesses: Edgelord is right, ${review.side}`
    : `Confesses: would bet ${review.side}`;

  return (
    <div className="sol">
      <h3 className="section">Sol · the case against</h3>
      <p className="sub">
        The devil&apos;s advocate argues the other side of every pick, then says what
        it would really bet. It never changes the pick.
      </p>

      {review.case_against && (
        <div className="case">
          {review.case_against.split(/\n\s*\n/).map((para, i) => (
            <p key={i}>{para.trim()}</p>
          ))}
        </div>
      )}

      <dl className="kv">
        <dt>Verdict</dt>
        <dd>
          <span className={`verdict ${review.agrees ? "agree" : "disagree"}`}>{verdict}</span>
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
              <span className={`res ${review.result}`}>{RESULT_LABEL[review.result]}</span>
            </dd>
          </>
        )}

        <dt>Model</dt>
        <dd>{review.model}</dd>
      </dl>
    </div>
  );
}
