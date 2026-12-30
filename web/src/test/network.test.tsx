// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { readFileSync } from "node:fs";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { pageFor } from "../site/routes";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it.each(["miner", "validator"])("copies the %s setup verbatim from the running guide", async (role) => {
  const docs = readFileSync("../docs/RUNNING.md", "utf8");
  const section = docs.split(`## Run a ${role}\n`)[1]!.split("```sh\n")[1]!.split("\n```")[0]!;
  const expected = section.split(/\n(?=python )/);
  const writeText = vi.fn().mockResolvedValue(undefined);
  vi.stubGlobal("navigator", { clipboard: { writeText } });
  const Page = pageFor(`/${role}s/`);
  const { container } = render(<Page />);
  expect(Array.from(container.querySelectorAll("pre code"), node => node.textContent)).toEqual(expected);
  for (const button of screen.getAllByRole("button", { name: /^Copy / })) {
    fireEvent.click(button);
    await within(button).findByText("Copied");
  }
  expect(writeText.mock.calls).toEqual(expected.map(command => [command]));
});

it("selects just the requested command when clipboard access is denied", async () => {
  vi.stubGlobal("navigator", { clipboard: { writeText: vi.fn().mockRejectedValue(new Error("Denied")) } });
  const Page = pageFor("/miners");
  const { container } = render(<Page />);
  fireEvent.click(screen.getByRole("button", { name: "Copy Miner command" }));
  expect((await screen.findByText(/copy the selected command manually/i)).getAttribute("role")).toBe("status");
  expect(window.getSelection()?.toString()).toBe(container.querySelectorAll("pre code")[1]!.textContent);
  expect(screen.queryByText("Copied")).toBeNull();
});

it("links each documented score weight to its illustrated explanation", () => {
  const docs = readFileSync("../docs/MECHANISM.md", "utf8");
  const weights = [...docs.matchAll(/^\| (\w+) \| (0\.\d+) \|/gm)];
  const Page = pageFor("/scoring/");
  render(<Page />);
  expect(weights).toHaveLength(7);
  for (const [, part, weight] of weights) {
    const percent = `${Number(weight) * 100}%`;
    const link = screen.getByRole("link", { name: new RegExp(`^${part}.*${percent}$`, "i") });
    const target = document.querySelector(link.getAttribute("href")!);
    expect(target?.querySelector("h3")?.textContent).toBe(link.textContent);
    expect(target?.querySelector("svg")).toBeTruthy();
  }
});
