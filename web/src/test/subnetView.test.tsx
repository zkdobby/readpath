// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Subnet } from "../app/subnet/Subnet";
import * as api from "../shared/api";
import type { SubnetState } from "../shared/types";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const state: SubnetState = {
  live: true, netuid: 12, network: "test", block: 80, round: 4,
  miners: [{ uid: 2, hotkey: "sample", strategy: "layout", ema: 0.2, tasks: 6, last_score: 0.7,
    last_baseline: 0.5, weight: 0.125, history: [[80, 0.7, 0.5]] }],
  recent: [{ task_id: "8897e967dc6d797415c3f6b3", round: 4, block: 80, uid: 2, kind: "notice", pages: 1,
    columns: 2, modes: ["rows"], score: 0, baseline: 0.5, gate: false, reason: "Page count changed", latency: 0.038,
    strategy: "layout", at: 100 }],
  weights_log: [{ block: 80, weights: { "2": 0.125 }, ok: true }],
  neurons: [{ uid: 2, hotkey: "sample", stake: 0, validator: false, serving: true, incentive: 0 }],
};

it("shows live weights and permits and keeps a gate reason with its task link", async () => {
  vi.spyOn(api, "getSubnet").mockResolvedValue({ source: "live", data: state });
  render(<Subnet />);
  const board = within(await screen.findByTestId("leaderboard"));
  expect(board.getByText("12.5%")).toBeTruthy();
  expect(screen.getByText("NetUID 12")).toBeTruthy();
  fireEvent.click(screen.getByText("Weights log (1)"));
  expect(screen.getByText("UID 2: 12.5%")).toBeTruthy();
  fireEvent.click(screen.getByText("Neurons (1)"));
  expect(screen.getByText("Validator permit: No · Serving: Yes")).toBeTruthy();
  const link = within(screen.getByTestId("recent-tasks")).getByRole("link");
  expect(link.textContent).toContain("38 ms · Copy rejected: Page count changed");
  expect(link.getAttribute("href")).toBe("#/tasks/8897e967dc6d797415c3f6b3");
});

it("pauses polling while hidden, retries stale data and stops after leaving the route", async () => {
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  const load = vi.spyOn(api, "getSubnet").mockResolvedValueOnce({ source: "live", data: state })
    .mockRejectedValueOnce(new Error("Gateway offline"))
    .mockResolvedValue({ source: "live", data: { ...state, live: false, miners: [], recent: [] } });
  const { unmount } = render(<Subnet />);
  await act(async () => { await vi.advanceTimersByTimeAsync(29_999); });
  expect(load).toHaveBeenCalledTimes(1);
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(screen.getByRole("alert").textContent).toContain("Showing the last update");
  expect(screen.getByTestId("leaderboard")).toBeTruthy();
  hidden.mockReturnValue(true);
  fireEvent(document, new Event("visibilitychange"));
  await act(async () => { await vi.advanceTimersByTimeAsync(90_000); });
  expect(load).toHaveBeenCalledTimes(2);
  hidden.mockReturnValue(false);
  await act(async () => { fireEvent(document, new Event("visibilitychange")); });
  expect(screen.getByText("Waiting for the validator")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  unmount();
  fireEvent(document, new Event("visibilitychange"));
  await vi.advanceTimersByTimeAsync(60_000);
  expect(load).toHaveBeenCalledTimes(3);
});
