// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { afterEach, expect, it, vi } from "vitest";
import { speakReading } from "./speech";

afterEach(() => { vi.unstubAllGlobals(); });

function play() {
  vi.stubGlobal("SpeechSynthesisUtterance", class {
    constructor(readonly text: string) {}
  });
  const synth = { speak: vi.fn<(u: SpeechSynthesisUtterance) => void>(), cancel: vi.fn() };
  const start = vi.fn();
  const finish = vi.fn();
  const stop = speakReading(synth, [
    { text: "Housing", spoken: "Heading level 2: Housing" }, { text: "Budget", spoken: "Budget" },
  ], start, finish);
  const current = () => synth.speak.mock.calls.at(-1)![0];
  return { synth, current, start, finish, stop };
}

it("speaks role announcements one at a time and highlights on actual speech start", () => {
  const { synth, current, start, finish, stop } = play();
  const event = {} as SpeechSynthesisEvent;
  expect(synth.speak).toHaveBeenCalledTimes(1);
  expect(current().text).toBe("Heading level 2: Housing");
  expect(start).not.toHaveBeenCalled();
  current().onstart!(event);
  current().onend!(event);
  expect(current().text).toBe("Budget");
  current().onstart!(event);
  expect(start.mock.calls).toEqual([[0], [1]]);
  current().onend!(event);
  expect(finish).toHaveBeenCalledWith(false);
  stop();
  expect(synth.cancel).not.toHaveBeenCalled();
});

it("ignores delayed events after a stop instead of restarting speech", () => {
  const { synth, current, start, finish, stop } = play();
  stop();
  stop();
  current().onstart!({} as SpeechSynthesisEvent);
  current().onend!({} as SpeechSynthesisEvent);
  current().onerror!({} as SpeechSynthesisErrorEvent);
  expect(synth.cancel).toHaveBeenCalledTimes(1);
  expect(synth.speak).toHaveBeenCalledTimes(1);
  expect(start).not.toHaveBeenCalled();
  expect(finish).not.toHaveBeenCalled();
});

it("reports a voice error and leaves the rest of the queue unsaid", () => {
  const { current, finish, synth } = play();
  current().onerror!({} as SpeechSynthesisErrorEvent);
  expect(finish).toHaveBeenCalledWith(true);
  expect(synth.speak).toHaveBeenCalledTimes(1);
});
