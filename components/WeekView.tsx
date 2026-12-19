import { Masthead, SyntheticBanner, WeekNav } from "@/components/Chrome";
import { GameCard } from "@/components/GameCard";
import Link from "next/link";
import { Slate } from "@/components/Slate";
import { units, clv } from "@/lib/format";
import { GlossaryLink } from "@/components/Glossary";
import { gamesForWeek, predictedWeeks } from "@/lib/data";
import type { SeasonPayload } from "@/lib/types";

/**
 * One week's slate. Rendered by `/week/[week]` and, for the newest week with
 * picks, by `/` itself -- so home never redirects and never goes stale.
 */
export function WeekView({ payload, week: n }: { payload: SeasonPayload; week: number }) {
  const games = gamesForWeek(payload.games, n);
  const weeks = predictedWeeks(payload.games);
  const picks = games.filter((g) => g.prediction).length;
  const best = games.filter((g) => g.prediction?.conviction === "best_bet").length;

  return (
    <>
      <Masthead payload={payload} />
      <SyntheticBanner payload={payload} />

      <WeekNav weeks={weeks} current={n} season={payload.season} />
      <div className="pulse">
        <div>Season <strong>{payload.record.overall.record} · {units(payload.record.overall.units)}</strong></div>
        {payload.record.best_bets && <div>Best bets <strong>{payload.record.best_bets.record} · {units(payload.record.best_bets.units)}</strong></div>}
        <div>Best bet CLV <strong>{clv(payload.record.best_bets?.avg_clv ?? null)}</strong></div>
        <div>Evidence <strong>{payload.evidence?.verdict ?? "Pending"}</strong></div>
      </div>

      <div className="slate-heading">
        <h2>Week {n}</h2>
        <p>{picks} of {games.length} picked · {best} best bet{best === 1 ? "" : "s"}</p>
      </div>

      {games.some(g => g.consensus) && <p className="note">
        <Link href={`/consensus?season=${payload.season}&week=${n}`}>
          Spread consensus · {games.filter(g => g.consensus?.spread.group === "Unanimous").length} unanimous · {games.filter(g => g.consensus?.spread.group === "Split").length} split →
        </Link>
      </p>}
      <Slate key={n} cards={games.map(g => {
        const p = g.prediction;
        const watch = !!p && !g.final && (!!g.recheck || p.timing?.action === "wait");
        const group = !p ? "Unpicked"
          : p.pick_type === "pass" || p.conviction === "coin_flip" ? "Passes"
          : p.conviction === "best_bet" ? "Best bets" : "Leans";
        return { id: g.game_id, group, watch, changed: !!g.recheck, card: <GameCard game={g} watch={watch} /> };
      })} />

      {/* Footer, below the slate: reference material for anyone who wants it,
          rather than something to read past on the way to the picks. */}
      <div className="primer">
        <p>
          The write-ups often mention{" "}
          <strong>Pythagorean win expectation</strong> — the record a team&rsquo;s
          points scored and allowed say it <em>should</em> have. A side well
          above it has been winning in ways that rarely last. But the line
          already knows every team&rsquo;s point differential: over ten seasons,
          betting against the luckier team was a coin flip against the spread.
          It explains a record; on its own it is not a reason to bet.
        </p>
        <GlossaryLink />
      </div>
    </>
  );
}
