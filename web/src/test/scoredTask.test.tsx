// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Task } from "../app/subnet/Task";
import * as api from "../shared/api";
import type { Reading, TaskDetail } from "../shared/types";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const reading: Reading = {
  tagged: false, heard_ops: 3, total_ops: 3, page_sizes: [[200, 300], [300, 500]],
  checks: { tagged: false, marked: false, language: false, title: false },
  utterances: ["Header", "Body", "Next page"].map((text, i) => ({
    role: "Text", text, spoken: text, page: i === 2 ? 1 : 0, scope: null, boxes: [[30, 180 - i * 20, 100, 200 - i * 20]],
  })),
};
const task: TaskDetail = {
  task_id: "8897e967dc6d797415c3f6b3", round: 1, block: 2, uid: 1, kind: "budget", pages: 2,
  columns: 1, modes: ["rows", "flow"], score: 0.9, baseline: 0.8, gate: true, reason: "ok", latency: 0.01,
  strategy: "layout", at: 100, parts: { order: 0.9 }, before: reading,
  after: { ...reading, tagged: true, utterances: reading.utterances.slice(1) },
  page_urls: ["/fixtures/page1.png", "/fixtures/page2.png"], tagged_url: "/fixtures/tagged.pdf",
};

it("maps PDF coordinates to each page and moves the highlight with keyboard focus", async () => {
  vi.spyOn(api, "getTask").mockResolvedValue({ source: "live", data: task });
  render(<Task id={task.task_id} />);
  const details = within(await screen.findByTestId("task-detail"));
  const before = details.getByTestId("reading-path-before");
  expect(before.querySelector("path")?.getAttribute("d")).toBe("M25 110 L25 130");
  expect(details.getByTestId("reading-path-after").querySelector("path")?.getAttribute("d")).toBe("M25 130");
  expect(before.querySelector("rect")?.getAttribute("y")).toBe("100");
  fireEvent.keyDown(details.getByRole("button", { name: "Header" }), { key: "ArrowDown" });
  expect(before.querySelector("rect")?.getAttribute("y")).toBe("120");
  fireEvent.click(details.getByRole("button", { name: "Next" }));
  expect(details.getByTestId("reading-path-before").querySelector("path")?.getAttribute("d")).toBe("M25 350");
  expect(details.getAllByText("Next page")).toHaveLength(2);
  expect(details.queryByText("Header")).toBeNull();
});

it("rejects an invalid link without a request and retries a mismatched response", async () => {
  const load = vi.spyOn(api, "getTask").mockResolvedValueOnce({ source: "live", data: { ...task, task_id: "other" } })
    .mockResolvedValue({ source: "live", data: { ...task, gate: false, after: null, tagged_url: null, parts: {} } });
  const { rerender } = render(<Task />);
  expect(screen.getByText("Invalid task link")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Compare readings");
  expect(load).not.toHaveBeenCalled();
  rerender(<Task id={task.task_id} />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Compare readings");
  expect(screen.queryByTestId("task-detail")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No tagged reading for this task.")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Budget");
  expect(screen.queryByTestId("download-tagged")).toBeNull();
});
