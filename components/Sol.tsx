import type { Review } from "@/lib/types";

const RESULT_LABEL = { win: "would have won", loss: "would have lost", push: "push" } as const;
const OVERRULE_LABEL = { win: "won", loss: "lost", push: "push" } as const;

/**
 * Sol's review: the case for the other side, in the voice of the dark, then
 * Sol's confession -- the side it would actually bet. Shown after Edgelord's
 * write-up because it argues against it. When Sol would bet the other side at
 * confidence 65 or more it overrules Edgelord, and its side is the pick; its
 * case then leads the write-up above, so it is not repeated here.
 */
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
        The devil&apos;s advocate argues the other side of every pick, then says what
        it would really bet. At confidence 65 or more against the pick, its side
        becomes the pick.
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
