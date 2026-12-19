import type { BenchmarkReport, SeasonPayload } from "@/lib/types";
import Link from "next/link";
import { SolRecord } from "@/components/Sol";
import { Masthead, SyntheticBanner } from "@/components/Chrome";
import { SummaryTable, NoInjuryTest } from "@/components/Stats";
import { loadSeason } from "@/lib/data";
import { pct, units } from "@/lib/format";

export const dynamic = "force-dynamic";

function Comparison({ report }: { report: Pick<BenchmarkReport, "models"> }) {
  return <>
    <div className="lab-table"><table>
        <thead><tr>{["Model", "Margin MAE", "Total MAE", "Brier", "ATS", "Units", "ROI", "CLV"].map(t => <th key={t}>{t}</th>)}</tr></thead>
        <tbody>{Object.entries(report.models).map(([name, m]) => <tr key={name}>
          <td>{name}</td><td>{m.margin_mae}</td><td>{m.total_mae}</td><td>{m.brier ?? "—"}</td>
          {name === "Market" ? <td colSpan={4}>Reference line</td> : <>
            <td>{m.record}</td><td>{units(m.units)}</td><td>{pct(m.roi)}</td><td>{m.clv ?? "—"}</td>
          </>}
        </tr>)}</tbody>
      </table></div>
    <details><summary>Winner calibration by probability band</summary>
      <p className="note">Each row compares expected and actual wins in a ten-point probability band. Ties and even projections are excluded.</p>
      <table><thead><tr><th>Model</th><th>Games</th><th>Expected</th><th>Actual</th></tr></thead>
        <tbody>{Object.entries(report.models).flatMap(([name, m]) => m.calibration.map((band, i) =>
          <tr key={name + i}><td>{name}</td><td>{band.n}</td><td>{pct(band.expected)}</td><td>{pct(band.observed)}</td></tr>))}</tbody>
      </table>
    </details>
  </>;
}

function Efficiency({ data }: { data: NonNullable<SeasonPayload["benchmark"]> }) {
  const { efficiency: trial, holdout } = data;
  if (!trial) return null;
  return <>
    <h3 className="section">Efficiency · {trial.pending.length} pending · {trial.games} final</h3>
    <p className="note">This model estimates margin and total without seeing the line. It weighs recent play efficiency, opponent strength, explosive plays, line performance, passing, rest, travel and typical venue weather. It assumes the last primary passer returns.</p>
    {trial.games > 0 && <Comparison report={trial} />}
    {trial.pending.length > 0 && <div className="lab-table"><table>
      <thead><tr><th>Away at home</th><th>Projection</th><th>Market</th><th>Margin gap</th></tr></thead>
      <tbody>{trial.pending.map(row => {
        const [away, home] = row.game_id.split("_").slice(2);
        const [margin, total] = row.forecasts.Efficiency;
        const [line, points] = row.forecasts.Market;
        const winner = (value: number) => value === 0 ? "Even" : (value > 0 ? home : away) + " by " + Math.abs(value).toFixed(1);
        return <tr key={row.game_id}>
          <td>{away} at {home}</td>
          <td>{winner(margin)} / {total.toFixed(1)}</td>
          <td>{winner(line)} / {points.toFixed(1)}</td>
          <td>{Math.abs(margin - line).toFixed(1)}</td>
        </tr>;
      })}</tbody>
    </table></div>}
    <p className="note">Projected winner and margin / total points. The gap measures disagreement with the market at capture. These forecasts are experimental.</p>
    {holdout && <details>
      <summary>2022–2025 holdout · {holdout.games.toLocaleString("en-US")} games</summary>
      <p className="note">Coefficients were fitted on {holdout.training_games.toLocaleString("en-US")} games from 2017–2021. Team ratings update after each week. The historical comparison uses closing lines, so closing line value is unavailable. The spread simulation assumes −110 odds at gaps of two points or more.</p>
      <Comparison report={holdout} />
      <div className="lab-table"><table>
        <thead><tr><th>Year</th><th>Games</th><th>Margin MAE</th><th>Market MAE</th><th>ATS</th><th>Units</th></tr></thead>
        <tbody>{Object.entries(holdout.seasons).map(([year, result]) => <tr key={year}>
          <td>{year}</td><td>{result.games}</td><td>{result.models.Efficiency.margin_mae}</td>
          <td>{result.models.Market.margin_mae}</td><td>{result.models.Efficiency.record}</td>
          <td>{units(result.models.Efficiency.units)}</td>
        </tr>)}</tbody>
      </table></div>
    </details>}
  </>;
}

export default async function Lab() {
  const data = await loadSeason();
  if (!data) return <><Masthead active="lab" /><p>Season unavailable.</p></>;
  const b = data.benchmark;
  const trial = data.coin_trial;
  return <>
    <Masthead active="lab" payload={data} />
    <SyntheticBanner payload={data} />
    <h2>Model lab</h2>
    <SolRecord games={data.games} />
    <Link href="/consensus">Compare all four forecasts by game →</Link>
    <p className="note">Only forecasts saved before kickoff enter the forward trials. Experiments never change the official record.</p>
    {b ? <>
      <Efficiency data={b} />
      {b.weekly && <>
        <h3 className="section">Weekly shadows · {b.weekly.pending.length} pending · {b.weekly.games} final</h3>
        <p className="note">Ridge and Blend run independently of live picks. Each game uses the first available spread and total captured by the weekly job, starting Tuesday. Figures show home margin / total points.</p>
        {b.weekly.games > 0 && <Comparison report={b.weekly} />}
        {b.weekly.pending.length > 0 && <div className="lab-table"><table>
          <thead><tr><th>Away at home</th><th>Market</th><th>Ridge</th><th>Blend</th></tr></thead>
          <tbody>{b.weekly.pending.map(row => <tr key={row.game_id}>
            <td>{row.game_id.split("_").slice(2).join(" at ")}</td>
            {["Market", "Ridge", "Blend"].map(k => <td key={k}>{row.forecasts[k].map(n => n.toFixed(1)).join(" / ")}</td>)}
          </tr>)}</tbody>
        </table></div>}
      </>}
      <h3 className="section">Paired with live picks</h3>
      <p className="note">All four forecasts use the market saved with each official pick. The line can differ from the weekly capture.</p>
      <div className="pulse">
        <div>Paired finals<strong>{b.games}</strong></div>
        <div>Pending<strong>{b.pending.length}</strong></div>
        <div>Outside trial<strong>{b.excluded}</strong></div>
        <div>Recipe<strong>{b.recipe}</strong></div>
      </div>
      <h3 className="section">Forecast accuracy</h3>
      {b.games ? <Comparison report={b} /> : <p>Waiting for the first paired final.</p>}
      {!!b.historical?.games && <>
        <h3 className="section">Historical replay · {b.historical.games} games</h3>
        <p className="note">Reconstructed using earlier weeks and saved pregame lines across multiple live versions. {b.historical.excluded} excluded. Separate from the forward trial.</p>
        <Comparison report={b.historical} />
      </>}
      <p className="note">Lower mean absolute error (MAE) and Brier scores are better. Win probabilities use a common 13.5-point standard deviation. Spread simulation requires a two-point gap and assumes −110 odds. Each model can qualify on different games.</p>
      {b.pending.length > 0 && <>
        <h3 className="section">Pregame forecasts</h3>
        <p className="note">Home margin / total points. Positive margins favour the home team. Ridge estimates offense and defense from prior scores. Blend averages Ridge and the market.</p>
        <div className="lab-table"><table><thead><tr><th>Away at home</th>{["Market","Live","Ridge","Blend"].map(k => <th key={k}>{k}</th>)}</tr></thead>
          <tbody>{b.pending.map(row => <tr key={row.game_id}>
            <td><Link href={`/game/${row.game_id}`}>{row.game_id.split("_").slice(2).join(" at ")}</Link></td>
            {["Market","Live","Ridge","Blend"].map(k => <td key={k}>{row.forecasts[k].map(n => n.toFixed(1)).join(" / ")}</td>)}
          </tr>)}</tbody>
        </table></div>
      </>}
    </> : <p className="note">The next benchmark sync will populate this comparison.</p>}
    <h3 className="section">Official results by version</h3>
    <p className="note">Each version played a different schedule. Use the paired forecasts above for direct comparisons.</p>
    <div className="lab-table"><SummaryTable label="Predictor" rows={data.record.by_version ?? {}} /></div>
    {trial && <>
      <h3 className="section">Passing on coin flips</h3>
      <p className="note">Selected blind versions from Week 14 onward · {trial.shadow.passes} passes including pending games.</p>
      <div className="lab-table"><SummaryTable label="Policy" rows={{ Original: trial.baseline, "Skip coin flips": trial.shadow }} /></div>
    </>}
    {data.no_injury && <><h3 className="section">Removing the injury factor</h3><NoInjuryTest n={data.no_injury} /></>}
  </>;
}
