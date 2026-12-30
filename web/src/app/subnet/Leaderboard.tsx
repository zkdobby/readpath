// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { Card } from "../../shared/Card";
import { EmptyState } from "../../shared/EmptyState";
import type { MinerStanding, SubnetState } from "../../shared/types";
import { useReducedMotion } from "../../shared/useMedia";
import { Measure } from "./common";
import { formatWeight, sparkline } from "./metrics";

function History({ history }: Pick<MinerStanding, "history">) {
  const points = sparkline(history);
  const last = points.at(-1);
  if (!last) return <>No scores yet</>;
  return <svg className="sn-history" viewBox="0 0 120 40" fill="none" role="img"
    aria-label={`Score vs baseline by task: ${history.map(([, s, b]) => `${s} vs ${b}`).join("; ")}`}>
    <g stroke="var(--acc)" strokeWidth="2.5">
      <polyline points={points.map(p => `${p.x},${p.scoreY}`).join(" ")} />
      <circle cx={last.x} cy={last.scoreY} r="1.5" />
    </g>
    <g stroke="var(--muted)" strokeWidth="1.75">
      <polyline strokeDasharray="4 3" points={points.map(p => `${p.x},${p.baselineY}`).join(" ")} />
      <circle cx={last.x} cy={last.baselineY} r="1" />
    </g>
  </svg>;
}

function Hotkey({ value }: { value: string }) {
  return <code title={value}>{value.length > 13 ? `${value.slice(0, 6)}…${value.slice(-5)}` : value}</code>;
}

export function Leaderboard({ miners }: Pick<SubnetState, "miners">) {
  const reduced = useReducedMotion();
  if (!miners.length) return <EmptyState title="Waiting for miner scores">
    <p>Standings appear when the validator scores its first task.</p>
  </EmptyState>;
  return <Card className="sn-board">
    <table data-testid="leaderboard" aria-label="Miners ranked by moving average lift" role="table">
      <thead role="rowgroup"><tr role="row">
        {["Miner", "Strategy", "Average lift", "Tasks", "Last score vs baseline", "Weight share", "History"].map(h =>
          <th key={h} role="columnheader" scope="col">{h}</th>)}
      </tr></thead>
      <tbody role="rowgroup">{miners.map((m, index) => (
        <motion.tr role="row" key={`${m.uid}:${m.hotkey}`} layout={reduced ? false : "position"}
          initial={reduced ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduced ? 0 : 0.3, delay: reduced ? 0 : Math.min(index, 5) * 0.05 }}>
          <th role="rowheader" scope="row">UID {m.uid}<Hotkey value={m.hotkey} /></th>
          <td role="cell" data-label="Strategy">{m.strategy || "Unspecified"}</td>
          <td role="cell" data-label="Average lift"><strong>{m.ema > 0 ? "+" : ""}{m.ema.toFixed(5)}</strong></td>
          <td role="cell" data-label="Tasks">{m.tasks}</td>
          <td role="cell" data-label="Last score vs baseline">{m.last_score?.toFixed(4) ?? "Pending"} <span>vs {m.last_baseline?.toFixed(4) ?? "pending"}</span></td>
          <td role="cell" data-label="Weight share">{formatWeight(m.weight)}<Measure value={m.weight} /></td>
          <td role="cell" data-label="History"><History history={m.history} /></td>
        </motion.tr>
      ))}</tbody>
    </table>
    <div className="sn-legend"><span>Score</span><span>Baseline</span>Oldest to newest</div>
  </Card>;
}

export function NetworkLog({ weights_log: log, neurons = [] }: SubnetState) {
  return <div className="sn-logs">
    <details>
      <summary>Weights log ({log.length})</summary>
      {log.length ? <ul tabIndex={0} aria-label="Weight submissions">{log.slice().reverse().map((entry, i) => <li key={`${entry.block}-${i}`}>
        <b>Block {entry.block}</b> · {entry.ok ? "Submitted" : "Not submitted"}
        <div>{Object.entries(entry.weights).map(([uid, weight]) => `UID ${uid}: ${formatWeight(weight)}`).join(" · ")}</div>
      </li>)}</ul> : <p>The validator has not submitted weights in this run.</p>}
    </details>
    <details>
      <summary>Neurons ({neurons.length})</summary>
      {neurons.length ? <ul tabIndex={0} aria-label="Neuron status">{neurons.map(n => <li key={n.uid}>
        <b>UID {n.uid}</b> <Hotkey value={n.hotkey} />
        <div>Validator permit: {n.validator ? "Yes" : "No"} · Serving: {n.serving ? "Yes" : "No"}</div>
      </li>)}</ul> : <p>No neurons in this snapshot.</p>}
    </details>
  </div>;
}
