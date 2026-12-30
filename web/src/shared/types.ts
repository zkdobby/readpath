// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
// Shapes returned by the Readpath gateway (gateway/app.py). Boxes are PDF points, origin bottom left.

export type Box = [number, number, number, number];

export interface Utterance {
  role: string; // H1..H6, P, LI, TH, TD, Figure, Text (untagged)
  text: string;
  spoken: string; // what a screen reader announces, e.g. "Heading level 2: 1. Roads"
  page: number;
  scope: string | null; // Column or Row for TH
  boxes: Box[];
}

export interface Checks {
  tagged: boolean;
  marked: boolean;
  language: boolean;
  title: boolean;
}

export interface Reading {
  tagged: boolean;
  utterances: Utterance[];
  heard_ops: number;
  total_ops: number;
  page_sizes: [number, number][];
  checks: Checks;
}

export interface SampleSummary {
  id: string;
  title: string;
  kind: string;
  pages: number;
  columns: number;
}

export interface SampleDetail {
  id: string;
  title: string;
  pages: number;
  job: string;
  page_urls: string[];
  before: Reading;
}

export interface MinerRow {
  uid: number;
  hotkey: string;
  strategy: string;
  latency: number;
  gate: boolean;
  reason: string;
  score?: number;
  agreement?: number | null;
}

export interface ScoreReport {
  gate: boolean;
  reason: string;
  score: number;
  parts: Record<string, number>;
  checks: Partial<Checks>;
}

export interface PageConfidence {
  page: number;
  confidence: number | null;
  flagged: boolean;
}

export interface RemediateResult {
  status: "done" | "failed";
  pages: number;
  miners: MinerRow[];
  before: Reading;
  after: Reading | null;
  best_uid: number | null;
  confidence: PageConfidence[];
  baseline?: number;
  score?: ScoreReport;
  job: string;
  source: "subnet" | "reference";
  tagged_url: string | null;
  page_urls: string[];
}

export interface Neuron {
  uid: number;
  hotkey: string;
  stake: number;
  validator: boolean;
  incentive: number;
  serving: boolean;
}

export interface MinerStanding {
  uid: number;
  hotkey: string;
  strategy: string;
  ema: number; // moving average of score minus baseline
  tasks: number;
  last_score: number | null;
  last_baseline: number | null;
  weight: number; // share of the validator's last weights
  history: [number, number, number][]; // [block, score, baseline]
}

export interface TaskRow {
  task_id: string;
  round: number;
  block: number | null;
  uid: number;
  kind: string;
  pages: number;
  columns: number;
  modes: string[];
  score: number;
  baseline: number;
  gate: boolean;
  reason: string;
  latency: number;
  strategy: string;
  at: number;
}

export interface WeightsEntry {
  block: number;
  weights: Record<string, number>;
  ok: boolean;
  hash?: string;
  error?: string;
}

export interface SubnetState {
  live: boolean;
  netuid: number | null;
  network?: string;
  block?: number | null;
  validator?: string;
  round?: number;
  updated_at?: number;
  neurons?: Neuron[];
  miners: MinerStanding[];
  recent: TaskRow[];
  weights_log: WeightsEntry[];
}

export interface TaskDetail extends TaskRow {
  parts: Record<string, number>;
  before: Reading;
  after: Reading | null;
  page_urls: string[];
  tagged_url: string | null;
}
