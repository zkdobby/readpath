// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { Reading } from "../shared/types";
import { ReadingView } from "./ReadingView";

const before: Reading = {
  page_sizes: [[200, 300], [300, 200]], tagged: false, heard_ops: 2, total_ops: 2,
  checks: { tagged: false, marked: false, language: false, title: false },
  utterances: ["Roads", "Water"].map((text, page) => ({
    role: "Text", text, spoken: text, page, scope: null, boxes: [[20, 30, 40, 50]],
  })),
};
const after: Reading = { ...before, tagged: true, utterances: before.utterances.map(line => ({
  ...line, role: "H2", spoken: `Heading level 2: ${line.text}`,
})) };
const urls = ["/fixtures/one.png", "/fixtures/two.png"];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("follows the speaking line onto the next page and stops when the reading changes", () => {
  const synth = { speak: vi.fn<(u: SpeechSynthesisUtterance) => void>(), cancel: vi.fn() };
  vi.stubGlobal("speechSynthesis", synth);
  vi.stubGlobal("SpeechSynthesisUtterance", class {});
  const { unmount } = render(<ReadingView before={before} after={after} urls={urls} />);
  expect(synth.speak).not.toHaveBeenCalled();
  expect(screen.getByText("Heading level 2")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Read aloud after tagging" }));
  act(() => {
    synth.speak.mock.calls[0]![0].onend!({} as SpeechSynthesisEvent);
    synth.speak.mock.calls[1]![0].onstart!({} as SpeechSynthesisEvent);
  });
  expect(screen.getByRole("img").getAttribute("src")).toBe(urls[1]);
  expect(screen.getByTestId("reading-after").querySelector("[aria-current]")?.textContent).toContain("Water");
  expect(screen.getByTestId("reading-path-after").querySelector(".fix-cursor")?.textContent).toBe("2");
  fireEvent.click(screen.getByRole("button", { name: "Before" }));
  expect(synth.cancel).toHaveBeenCalledOnce();
  expect(screen.getByTestId("reading-before").textContent).toContain("Water");
  fireEvent.click(screen.getByRole("button", { name: "Read aloud before tagging" }));
  unmount();
  expect(synth.cancel).toHaveBeenCalledTimes(2);
});

it("leaves the transcript and page controls available without speech support", () => {
  vi.stubGlobal("speechSynthesis", undefined);
  render(<ReadingView before={before} urls={urls} />);
  expect(screen.queryByRole("button", { name: /Read aloud/ })).toBeNull();
  expect(screen.getByRole("status").textContent).toContain("unavailable");
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "1" } });
  expect(screen.getByTestId("reading-before").textContent).toContain("Water");
});
