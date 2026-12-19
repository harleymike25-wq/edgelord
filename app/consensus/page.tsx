import { Masthead, SyntheticBanner } from "@/components/Chrome";
import { ConsensusBoard } from "@/components/ConsensusBoard";
import { loadSeason } from "@/lib/data";
import { solReview } from "@/lib/solComparison";

export const dynamic = "force-dynamic";

export default async function ConsensusPage({ searchParams }: {
  searchParams: Promise<{ week?: string; season?: string; view?: string }>;
}) {
  const params = await searchParams;
  const payload = await loadSeason(params.season ? Number(params.season) : undefined);
  const rows = (payload?.games ?? []).flatMap(g => g.consensus ? [{
    id: g.game_id, home: g.home_team, away: g.away_team, week: g.week,
    final: g.final, panel: g.consensus, sol: g.sol_v1 ? null : solReview(g),
    reviewSide: g.sol_v1?.review_side ?? null, reviewedMarket: g.prediction?.pick_type,
  }] : []);
  return <>
    <Masthead active="consensus" payload={payload ?? undefined} />
    {payload && <SyntheticBanner payload={payload} />}
    {rows.length ? <ConsensusBoard rows={rows} initialWeek={Number(params.week)} showDuel={params.view === "ai-vs-statistics"} />
      : <p className="empty">No saved model comparisons for this season yet.</p>}
  </>;
}
