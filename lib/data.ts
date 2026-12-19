import "server-only";

import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

import type {
  Calibration,
  Evidence,
  Game,
  NoInjury,
  RatingsPayload,
  RecordBlock,
  SeasonPayload,
  WeeklyPoint,
} from "./types";

const SNAPSHOT_DIR = path.join(process.cwd(), "public", "data");

/**
 * Firestore is the production backend, the local JSON snapshot is the
 * development one. The snapshot is what `edgelord sync` writes, so the two
 * always carry the same shape and the UI never branches on which is in use.
 */
function firestoreConfigured(): boolean {
  return Boolean(process.env.FIREBASE_SERVICE_ACCOUNT);
}

async function firestore() {
  const admin = await import("firebase-admin");
  if (!admin.apps.length) {
    admin.initializeApp({
      credential: admin.credential.cert(
        JSON.parse(process.env.FIREBASE_SERVICE_ACCOUNT as string),
      ),
    });
  }
  return admin.firestore();
}

async function loadFromFirestore(season: number): Promise<SeasonPayload> {
  const dbc = await firestore();

  const [gameSnap, metaSnap] = await Promise.all([
    dbc.collection("games").where("season", "==", season).get(),
    dbc.collection("meta").doc(`record-${season}`).get(),
  ]);

  const games = gameSnap.docs.map((d: { data: () => unknown }) => d.data() as Game);
  games.sort(
    (a, b) =>
      a.week - b.week ||
      a.gameday.localeCompare(b.gameday) ||
      (a.gametime_et ?? "").localeCompare(b.gametime_et ?? ""),
  );

  const meta = metaSnap.data() as
    | {
        record: RecordBlock;
        benchmark?: SeasonPayload["benchmark"];
        coin_trial?: SeasonPayload["coin_trial"];
        weekly: WeeklyPoint[];
        generated_at: string;
        evidence?: Evidence;
        calibration?: Calibration;
        no_injury?: NoInjury;
      }
    | undefined;

  return {
    season,
    generated_at: meta?.generated_at ?? new Date().toISOString(),
    games,
    benchmark: meta?.benchmark,
    coin_trial: meta?.coin_trial,
    record: meta?.record ?? emptyRecord(),
    weekly: meta?.weekly ?? [],
    // Travels with the record: a win rate shown without its verdict is the one
    // combination this project exists to avoid.
    evidence: meta?.evidence,
    calibration: meta?.calibration,
    no_injury: meta?.no_injury,
    synthetic: false,
    source: "firestore",
  };
}

function emptyRecord(): RecordBlock {
  return {
    overall: {
      plays: 0, passes: 0, record: "0-0", win_pct: null,
      units: 0, roi: null, avg_clv: null, clv_positive_pct: null,
    },
    by_market: {},
    by_confidence: {},
  };
}

async function snapshotSeasons(): Promise<number[]> {
  try {
    const files = await readdir(SNAPSHOT_DIR);
    return files
      .filter((f) => /^season-\d+\.json$/.test(f))
      .map((f) => Number(f.replace(/\D/g, "")))
      .sort((a, b) => a - b);
  } catch {
    return [];
  }
}

async function loadFromSnapshot(season: number): Promise<SeasonPayload> {
  const raw = await readFile(path.join(SNAPSHOT_DIR, `season-${season}.json`), "utf-8");
  return { ...(JSON.parse(raw) as SeasonPayload), source: "snapshot" };
}

export async function availableSeasons(): Promise<number[]> {
  if (firestoreConfigured()) {
    try {
      const dbc = await firestore();
      const snap = await dbc.collection("meta").get();
      const seasons = snap.docs
        .map((d: { id: string }) => Number(d.id.replace("record-", "")))
        .filter((n: number) => Number.isFinite(n))
        .sort((a: number, b: number) => a - b);
      if (seasons.length) return seasons;
      console.warn("No season records in Firestore");
    } catch (e) {
      console.error("Season load failed", e instanceof Error ? e.name : "Unknown");
      return [];
    }

  }
  return snapshotSeasons();
}

export async function loadSeason(season?: number): Promise<SeasonPayload | null> {
  const seasons = await availableSeasons();
  if (!seasons.length) return null;

  if (season !== undefined && !seasons.includes(season)) return null;
  const target = season ?? seasons[seasons.length - 1];
  try {
    const payload = firestoreConfigured()
      ? await loadFromFirestore(target)
      : await loadFromSnapshot(target);
    return payload;
  } catch (e) {
    console.error("Season load failed", e instanceof Error ? e.name : "Unknown");
    return null;
  }
}

/** Weeks that actually have a stored prediction, newest first. */
export function predictedWeeks(games: Game[]): number[] {
  const weeks = new Set<number>();
  for (const g of games) if (g.prediction) weeks.add(g.week);
  return [...weeks].sort((a, b) => b - a);
}

export function gamesForWeek(games: Game[], week: number): Game[] {
  return games.filter((g) => g.week === week);
}

export function findGame(games: Game[], gameId: string): Game | undefined {
  return games.find((g) => g.game_id === gameId);
}

/**
 * Power ratings for a season, from the `ratings-<season>` meta document or the
 * matching snapshot file. Null when sync has not written them yet -- the page
 * says so rather than rendering an empty table.
 */
export async function loadRatings(season: number): Promise<RatingsPayload | null> {
  // Firestore first; the local file covers development before the first sync
  // has pushed a ratings document. In a deploy the file is absent, so this
  // still returns null there rather than showing stale local numbers.
  if (firestoreConfigured()) {
    try {
      const dbc = await firestore();
      const snap = await dbc.collection("meta").doc(`ratings-${season}`).get();
      const doc = snap.data() as RatingsPayload | undefined;
      if (doc) return doc;
    } catch {
      // fall through to the snapshot
    }
  }
  try {
    const raw = await readFile(path.join(SNAPSHOT_DIR, `ratings-${season}.json`), "utf-8");
    return JSON.parse(raw) as RatingsPayload;
  } catch {
    return null;
  }
}
