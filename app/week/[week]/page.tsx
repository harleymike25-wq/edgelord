import { notFound } from "next/navigation";

import { WeekView } from "@/components/WeekView";
import { gamesForWeek, loadSeason } from "@/lib/data";

export const dynamic = "force-dynamic";

export default async function WeekPage({
  params,
  searchParams,
}: {
  searchParams: Promise<{ season?: string }>;
  params: Promise<{ week: string }>;
}) {
  const { week } = await params;
  const n = Number(week);
  if (!Number.isFinite(n)) notFound();

  const { season } = await searchParams;
  const payload = await loadSeason(season ? Number(season) : undefined);
  if (!payload) notFound();
  if (!gamesForWeek(payload.games, n).length) notFound();

  return <WeekView payload={payload} week={n} />;
}
