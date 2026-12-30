// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef } from "react";
import { Chip } from "../../shared/Chip";
import type { Loaded } from "../../shared/api";
import type { TaskRow } from "../../shared/types";
import { useEntrance } from "../../shared/useEntrance";
import { fraction } from "./metrics";
import "./subnet.css";

export function SourceLabel({ snapshot, stale = false }: { snapshot: Loaded<object>; stale?: boolean }) {
  const { data, source } = snapshot;
  const date = "recorded_at" in data && typeof data.recorded_at === "string" ? data.recorded_at.slice(0, 10) : "";
  if (source === "recorded") return <Chip>Recorded from the gateway{date && ` on ${date}`}</Chip>;
  return <Chip tone={stale ? "neutral" : "accent"}>{stale ? "Last gateway response" : "Live gateway"}</Chip>;
}

export function Measure({ value }: { value: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const { instant, visible } = useEntrance(ref);
  return <span className="sn-track" ref={ref} aria-hidden="true">
    <motion.span initial={false} animate={{ scaleX: visible ? fraction(value) : 0 }}
      transition={{ duration: instant ? 0 : 0.55, ease: "easeOut" }} />
  </span>;
}

const kinds = new Map(Object.entries({
  budget: "Budget", minutes: "Meeting minutes", notice: "Public notice", course: "Course guide", transit: "Service changes",
}));
const modes = new Map(Object.entries({
  flow: "Reading order", rows: "Across columns", colrev: "Right column first", shuffle: "Shuffled blocks",
  colmajor: "Tables by column",
}));

export function taskTitle(task: TaskRow) {
  return kinds.get(task.kind) ?? task.kind;
}

export function TaskSummary({ task }: { task: TaskRow }) {
  return <div className="sn-summary">
    <span>{task.columns} {task.columns === 1 ? "column" : "columns"} · Original order: {task.modes.map(m => modes.get(m) ?? m).join(" / ")}</span>
    <div><strong><span className="rp-sr-only">Score </span>{task.score.toFixed(4)}</strong> vs {task.baseline.toFixed(4)} baseline</div>
    <span>{Math.round(task.latency * 1000)} ms · {task.gate ? "Page layout preserved" : `Copy rejected: ${task.reason}`}</span>
  </div>;
}
