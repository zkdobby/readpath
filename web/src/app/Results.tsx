// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Card } from "../shared/Card";
import { Chip } from "../shared/Chip";
import { Reveal } from "../shared/Reveal";
import type { Checks, RemediateResult } from "../shared/types";
import "./Results.css";

const checks: [keyof Checks, string][] = [
  ["tagged", "Tagged"], ["marked", "Marked"], ["language", "Language"], ["title", "Title"],
];
const parts: Record<string, string> = {
  order: "Reading order", roles: "Roles", grouping: "Grouping", tables: "Tables", artifacts: "Artifacts",
  alt: "Alt text", syntax: "PDF structure", pairs: "Ordered pairs", adjacency: "Adjacent pairs",
};
const percent = new Intl.NumberFormat("en", { style: "percent", maximumFractionDigits: 1 });

function MachineChecks({ before, after }: { before: Checks; after: Checks }) {
  return (
    <Card>
      <h3>What changed in the PDF?</h3>
      {checks.every(([key]) => before[key]) && (
        <p>The original passes all four checks too. Listen to compare the reading order.</p>
      )}
      <table aria-label="Machine checks before and after tagging">
        <thead><tr><th scope="col">Check</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
        <tbody>{checks.map(([key, label]) => (
          <tr key={key}>
            <th scope="row">{label}</th><td>{before[key] ? "Pass" : "Fail"}</td>
            <td>{after[key] ? "Pass" : "Fail"}</td>
          </tr>
        ))}</tbody>
      </table>
    </Card>
  );
}

export function Results({ result }: { result: RemediateResult }) {
  const { score, baseline, before, after, confidence, miners } = result;
  const source = result.source === "reference" ? "reference miners" : "testnet miners";
  return (
    <section className="fix-results" aria-label="Results">
      {score && <Reveal>
        <Card>
          <h3>How closely does the reading match?</h3>
          <p>The tagged PDF scores <strong>{score.score.toFixed(2)}</strong>
            {baseline != null && <> compared with {baseline.toFixed(2)} for content order</>}. A perfect match with the sample’s answer key scores 1.</p>
          <dl className="fix-parts">
            {Object.entries(score.parts).map(([part, value]) => (
              <div key={part}>
                <dt>{parts[part] ?? part}</dt>
                <dd>{value.toFixed(2)}<span aria-hidden="true"><span style={{ transform: `scaleX(${value})` }} /></span></dd>
              </div>
            ))}
          </dl>
        </Card>
      </Reveal>}
      {after && <div className="fix-audit">
        <MachineChecks before={before.checks} after={after.checks} />
        <Card>
          <h3>Where do the miners agree?</h3>
          <p>Compare each page’s reading order with the other miners’ choices.</p>
          <ul>{confidence.map(({ page, confidence: value, flagged }) => (
            <li key={page}>
              <span>Page {page + 1}</span>
              <strong>{value === null ? "No peer comparison" : percent.format(value)}</strong>
              {flagged && <b>A person should check page {page + 1}.</b>}
            </li>
          ))}</ul>
        </Card>
      </div>}
      <Card>
        <h3>Responses from {source}</h3>
        <p>Readpath only selects a copy if the text and appearance match your original PDF.</p>
        <table aria-label={`Responses from ${source}`} className="fix-miners">
          <thead><tr>{["UID", "Strategy", "Matches original", "Agreement", "Time"].map(label => (
            <th scope="col" key={label}>{label}</th>
          ))}</tr></thead>
          <tbody>{miners.map(miner => (
            <tr key={miner.uid}>
              <th scope="row" data-label="UID">{miner.uid}</th>
              <td data-label="Strategy">{miner.strategy || "Unknown"} {miner.uid === result.best_uid && <Chip tone="accent">Selected</Chip>}</td>
              <td data-label="Matches original">{miner.gate ? "Yes" : "No"}</td>
              <td data-label="Agreement">{miner.agreement == null ? "Unavailable" : percent.format(miner.agreement)}</td>
              <td data-label="Time">{Math.round(miner.latency * 1000)} ms</td>
            </tr>
          ))}</tbody>
        </table>
      </Card>
    </section>
  );
}
