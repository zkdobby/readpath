// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useCallback, useState, type KeyboardEvent } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";
import { Container } from "../../shared/Container";
import { EmptyState } from "../../shared/EmptyState";
import { ErrorState } from "../../shared/ErrorState";
import { Section } from "../../shared/Section";
import { Skeleton } from "../../shared/Skeleton";
import { checkReading, getTask, resolveUrl } from "../../shared/api";
import { ReadingOverlay } from "../../shared/reading/ReadingOverlay";
import type { Reading, TaskDetail } from "../../shared/types";
import { Measure, SourceLabel, TaskSummary, taskTitle } from "./common";
import { useGateway } from "./useGateway";
import "./task.css";

function Transcript({ side, reading, src, page }: {
  side: "before" | "after"; reading: Reading; src: string; page: number;
}) {
  const [current, setCurrent] = useState(0);
  const lines = reading.utterances.filter(line => line.page === page);
  const label = side === "before" ? "Before tagging" : "After tagging";

  function move(event: KeyboardEvent<HTMLOListElement>) {
    let next: number;
    switch (event.key) {
      case "ArrowDown": next = current + 1; break;
      case "ArrowUp": next = current - 1; break;
      case "Home": next = 0; break;
      case "End": next = lines.length - 1; break;
      default: return;
    }
    event.preventDefault();
    event.currentTarget.querySelectorAll("button")[next]?.focus();
  }

  return <Card className="sn-transcript">
    <div className="sn-heading"><h3>{label}</h3><small>{lines.length} {lines.length === 1 ? "line" : "lines"}</small></div>
    <ReadingOverlay src={src} alt={`Page ${page + 1} ${label.toLowerCase()}. Reading order follows below.`}
      reading={reading} page={page} active={lines[current]} testId={`reading-path-${side}`} />
    {lines.length ? <ol aria-label={label} data-testid={`reading-${side}`} onKeyDown={move}>
      {lines.map((line, index) => <li key={index}>
        <button type="button" aria-current={current === index} tabIndex={current === index ? 0 : -1}
          onClick={() => setCurrent(index)} onFocus={() => setCurrent(index)}>
          {line.spoken || line.text}
        </button>
      </li>)}
    </ol> : <p>No text announced on this page.</p>}
  </Card>;
}

const partLabels = {
  order: "Reading order", roles: "Roles", grouping: "Grouping", tables: "Tables", artifacts: "Artifacts",
  alt: "Alt text", syntax: "PDF syntax", pairs: "Order: pairs", adjacency: "Order: adjacency",
};

function ScoreParts({ parts }: Pick<TaskDetail, "parts">) {
  const scores = Object.entries(partLabels).filter(([key]) => Number.isFinite(parts[key]));
  return <section aria-labelledby="sn-parts">
    <div className="sn-heading"><h2 id="sn-parts">Inside the score</h2><a href="/scoring/">How scoring works</a></div>
    {scores.length ? <Card><dl className="sn-parts">
      {scores.map(([key, label]) => <div key={key}>
        <dt>{label}</dt><dd>{parts[key]!.toFixed(4)}<Measure value={parts[key]!} /></dd>
      </div>)}
    </dl></Card> : <p>No individual scores for this task.</p>}
  </section>;
}

function Comparison({ task }: { task: TaskDetail }) {
  const [page, setPage] = useState(0);
  const src = task.page_urls[page];
  if (!src) return <EmptyState title="No page preview for this task" />;
  return <section aria-labelledby="sn-paths">
    <div className="sn-heading">
      <h2 id="sn-paths">Reading paths</h2>
      {task.page_urls.length > 1 && <div className="sn-pages">
        <Button variant="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</Button>
        <span role="status">Page {page + 1} of {task.page_urls.length}</span>
        <Button variant="secondary" disabled={page + 1 === task.page_urls.length} onClick={() => setPage(page + 1)}>Next</Button>
      </div>}
    </div>
    <p>Follow the gold line in reading order. Select a line or use the up and down arrows to highlight its words.</p>
    <div className="sn-comparison" key={page}>
      <Transcript side="before" reading={task.before} src={src} page={page} />
      {task.after ? <Transcript side="after" reading={task.after} src={src} page={page} /> :
        <Card><h3>After tagging</h3><p>No tagged reading for this task.</p></Card>}
    </div>
  </section>;
}

async function loadTask(id: string) {
  const { source, data } = await getTask(id);
  if (data.task_id !== id) throw new Error("Unexpected task");
  if (data.after) checkReading(data.after);
  const page_urls = data.page_urls.map(resolveUrl);
  const tagged_url = data.tagged_url ? resolveUrl(data.tagged_url) : null;
  return { source, data: { ...data, page_urls, tagged_url } };
}

function ScoredTask({ id }: { id: string }) {
  const load = useCallback(() => loadTask(id), [id]);
  const { snapshot, failed, retry } = useGateway(load);
  if (failed) return <><h1>Compare readings</h1><ErrorState title="Could not open this task" onRetry={retry}>
    <p>Try again or choose a recent task on the leaderboard.</p>
  </ErrorState></>;
  if (!snapshot) return <><h1>Compare readings</h1><Skeleton label="Loading the scored PDF" lines={6} /></>;
  const task = snapshot.data;
  return <article className="sn-result" data-testid="task-detail">
    <div className="sn-heading">
      <h1>{taskTitle(task)}</h1>
      <div role="status"><SourceLabel snapshot={snapshot} /></div>
    </div>
    <Card className="sn-heading sn-task-info">
      <div>
        <b>Round {task.round} · UID {task.uid}{task.strategy && ` · ${task.strategy}`}</b>
        <TaskSummary task={task} />
      </div>
      {task.tagged_url && <Button data-testid="download-tagged" href={task.tagged_url} download="readpath-tagged.pdf">
        Download tagged PDF
      </Button>}
    </Card>
    <Comparison task={task} />
    <ScoreParts parts={task.parts} />
  </article>;
}

export function Task({ id }: { id?: string }) {
  return <Section className="sn-view">
    <Container>
      <a href="#/subnet"><span aria-hidden="true">← </span>Back to leaderboard</a>
      {id ? <ScoredTask key={id} id={id} /> : <><h1>Compare readings</h1><EmptyState title="Invalid task link">
        <p>Choose a recent task on the leaderboard.</p>
      </EmptyState></>}
    </Container>
  </Section>;
}
