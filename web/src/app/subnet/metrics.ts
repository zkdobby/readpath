// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { MinerStanding } from "../../shared/types";

export type SubnetRoute = { page: "subnet" } | { page: "task"; id: string } | { page: "invalid" };

/** Leave non-network routes to the PDF workspace. Never decode a path into a task ID. */
export function parseSubnetRoute(hash: string): SubnetRoute | null {
  if (hash === "#/subnet") return { page: "subnet" };
  if (hash !== "#/tasks" && !hash.startsWith("#/tasks/")) return null;
  const id = hash.slice("#/tasks/".length);
  return /^[a-f0-9]{24}$/.test(id) ? { page: "task", id } : { page: "invalid" };
}

export function fraction(value: number): number {
  return Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
}

const percent = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 2 });

export function formatWeight(value: number): string {
  if (!Number.isFinite(value)) return "Unavailable";
  if (value > 0 && value < 0.0001) return "<0.01%";
  if (value < 1 && value > 0.9999) return ">99.99%";
  return percent.format(fraction(value));
}

/** One step per task, even when two tasks share a block. Both lines use the full 0 to 1 scale. */
export function sparkline(history: MinerStanding["history"]) {
  return history.map(([block, score, baseline], index) => ({
    block,
    x: history.length === 1 ? 60 : 2 + 116 * index / (history.length - 1),
    scoreY: 38 - 36 * fraction(score),
    baselineY: 38 - 36 * fraction(baseline),
  }));
}
