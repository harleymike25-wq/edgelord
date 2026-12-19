export type PickType = "spread" | "total" | "pass";
export type PickResult = "win" | "loss" | "push";

/** How much a pick is worth acting on. Every game gets a side. */
export type Conviction = "best_bet" | "lean" | "coin_flip" | "pass";

export interface Prediction {
  version?: string;
  calibrated?: { n: number; pct: number; low: number; high: number } | null;
  id: number;
  model: string;
  created_at: string;
  run_label: string;
  pick_type: PickType;
  pick_side: string;
  conviction: Conviction;
  /** Stored as "the picked side is favoured by N". Books display the inverse. */
  line_at_pick: number | null;
  price_at_pick: number | null;
  confidence: number;
  projected_margin: number;
  projected_total: number;
  /** One line, no statistics -- for scanning a slate. */
  headline?: string | null;
  /** The pick line, each team's situation, how it plays out, then the matchup and what could flip it; separated by blank lines. */
  paragraph: string;
  key_factors: string[];
  /** The model's own ledger of what it weighed, including what argued against it. */
  decision_table?: DecisionRow[];
  data_gaps: string[];
  /** Points the projection beat the line by, toward the pick. At or under 1 is a coin flip. */
  edge?: number | null;
  /** Whether to bet the pick early in the week or wait, from key numbers. */
  timing?: Timing | null;
}

export interface Timing {
  action: "bet_now" | "wait" | "no_rush" | "not_rated";
  /** Plain-language reason, naming the number. */
  reason: string;
  hours_to_kickoff?: number | null;
  /** Points the line has moved since it opened; positive is worse for the pick. */
  moved_since_open?: number;
}

export interface Result {
  pick_result: PickResult;
  profit_units: number;
  /** Positive means we held a better number than the market closed at. */
  clv_points: number | null;
  closing_line: number | null;
  closing_total: number | null;
}

/** One paired metric: an offence against what that defence allows. */
export interface UnitMetric {
  offense: number;
  defense_allows: number;
  league_avg: number;
  /** What this offence projects to do against this defence. */
  projected: number;
  /** Relative to league average. Positive favours the offence. */
  edge: number;
}

export interface UnitPairing {
  matchup: string;
  verdict?: string;
  epa_per_play?: UnitMetric;
  success_rate?: UnitMetric;
  explosive_rate?: UnitMetric;
  red_zone_td_pct?: UnitMetric;
  third_down_rate?: UnitMetric;
  pressure?: {
    defense_generates: number;
    offense_allows: number;
    /** Positive means the pass rush beats the protection. */
    edge_to_defense: number;
  };
  plays_per_game?: { offense: number; defense_faces: number };
}

export interface UnitRatings {
  units: UnitPairing[];
  biggest_mismatch: string | null;
  note?: string;
}

export interface H2HMeeting {
  season: number;
  week: number;
  at: string;
  score: string;
  spread_line: number | null;
  winner: string;
  covered: string;
  total: number | null;
  total_line: number | null;
}

export interface HeadToHead {
  meetings: number;
  recent: H2HMeeting[];
  [key: string]: unknown;
}

export type ForecastName = "Edgelord" | "Sol" | "Ridge" | "Efficiency" | "Blend";
export interface SolForecast {
  model: string;
  forecast_at: string;
  home: number;
  away: number;
  reasoning: string;
  side: string;
  blind_result: PickResult | null;
  reviewed_at: string | null;
  review_side: string | null;
  review_result: PickResult | null;
  confidence: number | null;
  case_against: string | null;
  weakest_point: string | null;
}
export type ConsensusMarket = "spread" | "winner" | "totals";
export interface Decision {
  actual_side?: -1 | 0 | 1 | null;
  group: "Unanimous" | "Split" | "On line" | "Incomplete";
  side: -1 | 0 | 1;
  votes: Partial<Record<ForecastName, -1 | 0 | 1>>;
  outcome: "win" | "loss" | "push" | null;
  span: number;
}
export type Consensus = Record<ConsensusMarket, Decision> & {
  forecasts: Partial<Record<ForecastName, [number, number]>>;
  source: ForecastName;
  line: number;
  total: number;
  moved: boolean;
};

export interface Game {
  sol_v1?: SolForecast;
  consensus?: Consensus;
  line_history?: { at: string; line: number }[];
  game_id: string;
  season: number;
  week: number;
  game_type: string;
  gameday: string;
  weekday: string | null;
  gametime_et: string | null;
  home_team: string;
  away_team: string;
  stadium: string | null;
  roof: string | null;
  referee: string | null;
  divisional: boolean;
  home_coach: string | null;
  away_coach: string | null;
  closing_spread_home: number | null;
  closing_total: number | null;
  /** American odds from the schedule feed; absent on documents synced before they were added. */
  home_moneyline?: number | null;
  away_moneyline?: number | null;
  final: { home: number; away: number } | null;
  prediction: Prediction | null;
  result: Result | null;
  /** Unit-vs-unit ratings lifted from the feature pack the pick was built on. */
  unit_ratings?: UnitRatings | null;
  head_to_head?: HeadToHead | null;
  /** Every input that moved the number, not just the ones the prose named. */
  factors?: Factors | null;
  /** Present only on losses: what went wrong and whether it was reasoning or variance. */
  post_mortem?: PostMortem | null;
  /** Sol's devil's-advocate review of the standing pick. */
  review?: Review | null;
  /** The pick's inputs changed after it was made and it has not been rerun. */
  recheck?: { checked_at: string; reasons: string[] } | null;
}

export type MissVerdict =
  | "thesis_wrong"
  | "thesis_right_variance"
  | "bad_input"
  | "data_gap";

/** How badly the pick lost against its number, not in units. */
export type MissSeverity =
  | "photo_finish"
  | "near_miss"
  | "clear"
  | "decisive"
  | "blowout";

/**
 * Arithmetic of a losing pick, computed from stored data rather than written by
 * the model. Spread fields and total fields are mutually exclusive.
 */
export interface Miss {
  pick_type: PickType;
  pick_side: string;
  line: number | null;
  home_team: string;
  away_team: string;
  home_score: number;
  away_score: number;
  confidence: number | null;
  conviction: Conviction | null;
  clv_points: number | null;
  profit_units: number | null;
  /** True when the pick was laying points, false when receiving, null on totals. */
  underdog: boolean | null;
  /** How many points short of covering, positive on every loss. */
  points_short: number | null;
  severity: MissSeverity | null;
  /** The edge the pick claimed: projection minus the number it had to beat. */
  projected_edge?: number | null;
  /** Signed projection error, projected minus actual. */
  projection_error?: number | null;
  actual_margin?: number | null;
  projected_margin?: number | null;
  actual_total?: number | null;
  projected_total?: number | null;
  /**
   * The pick needed a result its own projection did not forecast, so it had no
   * edge by its own arithmetic. Never a variance excuse.
   */
  contradicted_own_projection: boolean | null;
  key_factors: string[];
  factors: {
    /** Rows that pointed at the side that lost, heaviest first. */
    argued_for_pick: DecisionRow[];
    /** Rows that pointed the other way and were outvoted, heaviest first. */
    argued_against_pick: DecisionRow[];
    carried_no_side: DecisionRow[];
    heaviest_wrong: DecisionRow | null;
    heaviest_right: DecisionRow | null;
  };
}

/**
 * Sol (an OpenAI model) argues the other side of every pick, then names the
 * side it would honestly bet. Only that side is graded; it never changes the
 * pick.
 */
export interface Review {
  model: string;
  created_at: string;
  /** The side Sol would actually bet at the pick's number. */
  side: string;
  /** Sol agreed with Edgelord's own pick. */
  agrees: boolean;
  /** Sol's side replaced Edgelord's as the official pick. */
  overruled?: boolean;
  /** Edgelord's pick, whether or not it still stands. */
  edgelord_side?: string;
  /** 50 (coin flip) to 100. */
  confidence: number | null;
  weakest_point: string | null;
  case_against: string | null;
  /** Sol's side graded at the pick's number, once the pick is graded. */
  result: "win" | "loss" | "push" | null;
}

export interface PostMortem {
  verdict: MissVerdict | null;
  explanation: string | null;
  lesson: string | null;
  miss: Miss;
}

export interface DecisionRow {
  factor: string;
  reading: string;
  /** Team abbreviation this factor points to, or "neither". */
  favors: string;
  weight: "decisive" | "strong" | "moderate" | "slight" | "none";
}

export interface Injury {
  player: string;
  position: string | null;
  /** Game designation, or the practice status when there is no designation. */
  status: string | null;
  injury: string | null;
  practice: string | null;
  snap_pct_prior: number | null;
  starter: boolean;
}

export interface RosterMove {
  player: string;
  position: string | null;
  snap_pct_2025: number | null;
  side: "offense" | "defense";
  /** Departures carry where they went; arrivals carry where they came from. */
  now?: string | null;
  from?: string | null;
}

export interface RosterTurnover {
  offense_continuity: number | null;
  defense_continuity: number | null;
  overall_continuity: number | null;
  departures: RosterMove[];
  arrivals: RosterMove[];
  reading?: string | null;
}

export interface PriorSeasonRecord {
  wins: number;
  losses: number;
  ties: number;
  points_for: number;
  points_against: number;
  point_diff_per_game: number | null;
  win_pct: number | null;
  pythagorean_win_pct: number | null;
  pythagorean_delta: number | null;
  one_score_wins: number;
  one_score_losses: number;
  turnover_margin: number | null;
  own_fg_pct: number | null;
  opp_fg_pct: number | null;
}

export interface Weather {
  roof: string | null;
  indoor: boolean;
  source?: string | null;
  note?: string | null;
  temp_f?: number | null;
  wind_mph?: number | null;
  wind_gust_mph?: number | null;
  precip_probability_pct?: number | null;
  precip_inches?: number | null;
  humidity_pct?: number | null;
}

export interface SituationSide {
  rest_days: number | null;
  off_bye: boolean;
  short_week: boolean;
  travel_miles: number | null;
  timezone_shift_hours: number | null;
  altitude_change_ft: number | null;
  consecutive_road_games: number | null;
}

export interface Situation {
  kickoff_slot: string | null;
  is_primetime: boolean;
  neutral_site: boolean;
  divisional: boolean;
  venue: string | null;
  home: SituationSide;
  away: SituationSide;
}

export interface Factors {
  weather?: Weather | null;
  situation?: Situation | null;
  home?: {
    roster_turnover?: RosterTurnover | null;
    prior_season_record?: PriorSeasonRecord | null;
    injuries?: Injury[] | null;
  } | null;
  away?: {
    roster_turnover?: RosterTurnover | null;
    prior_season_record?: PriorSeasonRecord | null;
    injuries?: Injury[] | null;
  } | null;
}

export interface Summary {
  plays: number;
  passes: number;
  /** Live picks made but not yet graded. Only present on the overall summary. */
  pending?: number;
  record: string;
  win_pct: number | null;
  units: number;
  roi: number | null;
  avg_clv: number | null;
  clv_positive_pct: number | null;
}

export interface RecordBlock {
  by_version?: Record<string, Summary>;
  /** The headline: only picks the model would actually have staked. */
  best_bets?: Summary;
  overall: Summary;
  by_conviction?: Record<string, Summary>;
  by_market: Record<string, Summary>;
  by_confidence: Record<string, Summary>;
}

export interface WeeklyPoint {
  week: number;
  avg_clv: number | null;
  units: number;
  plays: number;
}

export type Verdict =
  | "no signal yet"
  | "early, unproven"
  | "promising"
  | "established";

/** How much the record itself should be believed. */
/** Learned corrections to the blind predictor's factor points (bot/edgelord/calibration.py). */
export interface Calibration {
  n_games: number;
  multipliers: Record<string, number>;
  factors: Record<string, { games: number; avg_points: number; multiplier: number }>;
  rmse_raw: number | null;
  rmse_calibrated: number | null;
}

/** The blind picks replayed with injury points at zero (bot/edgelord/no_injury.py). */
export interface NoInjuryTally {
  record: string;
  wins: number;
  losses: number;
  units: number;
}

export interface NoInjuryPeriod {
  games: number;
  /** Games where the replay took the other side. */
  differ: number;
  as_made: NoInjuryTally;
  no_injury: NoInjuryTally;
}

export interface NoInjury {
  /** First week of the real test; earlier weeks were seen before it was set up. */
  start_week: number;
  hindsight: NoInjuryPeriod;
  test: NoInjuryPeriod;
  /** Unplayed games where the replay takes the other side. */
  upcoming: { game_id: string; week: number; pick: string; no_injury: string }[];
}

export interface Evidence {
  verdict: Verdict;
  /** 0-100, dominated by sample size and closing line value. */
  score: number;
  plays_decided: number;
  record: string;
  win_pct: number | null;
  breakeven_pct: number;
  win_pct_95_interval: [number, number];
  p_value_vs_breakeven: number;
  plays_needed_for_confidence: number;
  units: number;
  clv: {
    plays: number;
    mean: number | null;
    positive_rate?: number;
    significant: boolean;
    z?: number;
  };
  discrimination: {
    plays?: number;
    measurable: boolean;
    informative?: boolean;
    low_half_win_pct?: number;
    high_half_win_pct?: number;
  };
  reasons: string[];
}

export interface BenchmarkReport {
    recipe: string;
    games: number;
    excluded: number;
    pending: { game_id: string; captured_at: string; forecasts: Record<string, [number, number]> }[];
    models: Record<string, {
      margin_mae: number; total_mae: number; brier: number | null;
      record: string; units: number; roi: number | null; clv: number | null;
      calibration: { n: number; expected: number; observed: number }[];
    }>;
}

type Trial = Omit<BenchmarkReport, "excluded">;
type Evaluation = Pick<Trial, "models" | "games">;

export interface SeasonPayload {
  benchmark?: BenchmarkReport & {
    historical?: BenchmarkReport;
    weekly?: Trial;
    efficiency?: Trial;
    holdout?: (Evaluation & { training_games: number; seasons: Record<string, Evaluation> }) | null;
  };
  coin_trial?: { baseline: Summary; shadow: Summary } | null;
  season: number;
  generated_at: string;
  games: Game[];
  record: RecordBlock;
  weekly: WeeklyPoint[];
  evidence?: Evidence;
  calibration?: Calibration;
  no_injury?: NoInjury;
  /** True when the data is placeholder output from scripts/seed_dev_snapshot.py. */
  synthetic: boolean;
  /** Which backend served this payload. */
  source?: "firestore" | "snapshot";
}

/** One ATS line from the ratings replay: betting the rating's side at -110. */
export interface RatingsAts {
  games: number;
  w: number;
  l: number;
  p: number;
  win_pct: number | null;
  units: number;
  z_vs_breakeven: number | null;
}

export interface RatingsEvaluation {
  games: number;
  model?: { mae: number; rmse: number };
  market?: { mae: number; rmse: number };
  /** Weight the rating earns next to the line: 0 = adds nothing, 1 = replaces it. */
  market_weight?: { beta: number; se: number | null };
  mean_abs_disagreement?: number;
  dog_share?: number | null;
  /** Keyed by minimum disagreement with the market, e.g. "0+", "2+". */
  ats?: Record<string, RatingsAts>;
}

/** Written by `edgelord sync` from bot/edgelord/ratings.py. No model calls. */
export interface RatingsPayload {
  season: number;
  week: number;
  generated_at: string;
  home_field: number;
  teams: { rank: number; team: string; rating: number; change: number | null }[];
  /** Home margins, positive = home favoured -- the same sign as spread_line. */
  slate: {
    game_id: string;
    home_team: string;
    away_team: string;
    projected: number | null;
    market: number | null;
  }[];
  params: Record<string, number>;
  tuned_on: [number, number];
  test_seasons: [number, number];
  replay: RatingsEvaluation;
  live: RatingsEvaluation;
}
