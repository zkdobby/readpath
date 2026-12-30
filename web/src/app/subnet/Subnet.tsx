// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Card } from "../../shared/Card";
import { Container } from "../../shared/Container";
import { EmptyState } from "../../shared/EmptyState";
import { ErrorState } from "../../shared/ErrorState";
import { Reveal } from "../../shared/Reveal";
import { Section } from "../../shared/Section";
import { Skeleton } from "../../shared/Skeleton";
import { getSubnet } from "../../shared/api";
import { NETWORK, NETUID } from "../../shared/config";
import type { SubnetState, TaskRow } from "../../shared/types";
import { Leaderboard, NetworkLog } from "./Leaderboard";
import { SourceLabel, TaskSummary, taskTitle } from "./common";
import { parseSubnetRoute } from "./metrics";
import { useGateway } from "./useGateway";

function Snapshot({ data }: { data: SubnetState }) {
  const local = data.network === "offline";
  const netuid = local ? null : data.netuid ?? NETUID;
  const updated = data.updated_at != null ? new Date(data.updated_at * 1000) : null;
  return <dl className="sn-strip">
    <div><dt>Network</dt><dd>{local ? "Local run" : data.network || NETWORK}</dd></div>
    <div><dt>Subnet</dt><dd>{netuid == null ? NETWORK : `NetUID ${netuid}`}</dd></div>
    <div><dt>Block</dt><dd>{data.block ?? (local ? "Off chain" : "Pending")}</dd></div>
    <div><dt>Round</dt><dd>{data.round ?? "Pending"}</dd></div>
    <div><dt>Last update</dt><dd>{updated && Number.isFinite(updated.valueOf()) ?
      <time dateTime={updated.toISOString()}>{updated.toISOString().slice(0, 19).replace("T", " ")} UTC</time> : "Pending"}</dd></div>
  </dl>;
}

function RecentTasks({ tasks }: { tasks: TaskRow[] }) {
  return <section data-testid="recent-tasks" aria-labelledby="sn-recent">
    <h2 id="sn-recent">Recent tasks</h2>
    {tasks.length ? <div className="sn-tasks">{tasks.map((task, i) => (
      <Reveal key={task.task_id} index={i}>
        <a href={`#/tasks/${task.task_id}`} className="sn-task-link">
          <Card>
            <small>Round {task.round} · UID {task.uid}</small>
            <h3>{taskTitle(task)}</h3>
            <TaskSummary task={task} />
            <span>Compare readings <span aria-hidden="true">→</span></span>
          </Card>
        </a>
      </Reveal>
    ))}</div> : <p>Open a task here once the validator has scored a PDF.</p>}
  </section>;
}

export function Subnet() {
  const { snapshot, failed, retry } = useGateway(getSubnet, true);
  const data = snapshot?.data;
  // Only the latest three tasks have full readings in the recording.
  const tasks = data?.recent.filter(t => parseSubnetRoute(`#/tasks/${t.task_id}`)?.page === "task")
    .slice(0, snapshot?.source === "recorded" ? 3 : 30) ?? [];
  return <Section className="sn-view">
    <Container>
      <div className="sn-heading">
        <h1>Miner leaderboard</h1>
        <div role="status">
          {snapshot && <SourceLabel snapshot={snapshot} stale={failed} />}
          {data?.round != null && <span className="rp-sr-only"> Round {data.round}</span>}
        </div>
      </div>
      <p>Compare {snapshot?.source === "recorded" && data?.network === "offline" ? "reference miners" : "miners"} by their
        moving average lift over the content-order baseline. <a href="/scoring/">How scoring works</a></p>
      {failed && <ErrorState title="Could not refresh the leaderboard" onRetry={retry}>
        {data && <p>Showing the last update.</p>}
      </ErrorState>}
      {!data && !failed && <Skeleton label="Loading miner scores" lines={6} />}
      {data && <>
        <Snapshot data={data} />
        {!data.live && !data.miners.length ? <EmptyState title="Waiting for the validator">
          <p>The gateway is ready. This page checks for scores every 30 seconds while open.</p>
        </EmptyState> : <Leaderboard miners={data.miners} />}
        <NetworkLog {...data} />
        <RecentTasks tasks={tasks} />
      </>}
    </Container>
  </Section>;
}
