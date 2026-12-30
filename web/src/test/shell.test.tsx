// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Layout } from "../shared/Layout";
import { PathLine } from "../shared/PathLine";
import { SiteHeader } from "../shared/SiteHeader";
import { Stat } from "../shared/Stat";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  document.documentElement.removeAttribute("data-theme");
  localStorage.clear();
});

it("opens on focus, wraps through the links and restores focus on Escape", () => {
  render(<SiteHeader />);
  const product = screen.getByRole("button", { name: "Product" });
  act(() => product.focus());
  expect(product.getAttribute("aria-expanded")).toBe("true");
  const menu = screen.getByRole("menu", { name: "Product" });
  const fix = within(menu).getByRole("menuitem", { name: "Fix a PDF" });
  const pricing = within(menu).getByRole("menuitem", { name: "Pricing" });
  fireEvent.keyDown(product, { key: "ArrowDown" });
  expect(document.activeElement).toBe(fix);
  fireEvent.keyDown(fix, { key: "ArrowUp" });
  expect(document.activeElement).toBe(pricing);
  fireEvent.keyDown(pricing, { key: "Escape" });
  expect(document.activeElement).toBe(product);
  expect(product.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByRole("menu")).toBeNull();

  fireEvent.keyDown(product, { key: "ArrowUp" });
  expect(document.activeElement).toBe(screen.getByRole("menuitem", { name: "Pricing" }));
  fireEvent.keyDown(document.activeElement!, { key: "ArrowRight" });
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Network" }));
  expect(screen.getByRole("menuitem", { name: "Live subnet" }).getAttribute("href")).toBe("/app/#/subnet");
});

it("closes the open menu on outside click and keeps footer destinations in sync", () => {
  render(<Layout><h1>Readpath</h1></Layout>);
  const footer = within(screen.getByRole("navigation", { name: "Footer" }));
  for (const name of ["Product", "Network", "Developers", "Company"]) {
    const trigger = screen.getByRole("button", { name });
    fireEvent.click(trigger);
    const links = within(screen.getByRole("menu", { name })).getAllByRole("menuitem");
    for (const item of links) {
      const link = footer.getByRole("link", { name: item.getAttribute("aria-label")! });
      expect(link.getAttribute("href")).toBe(item.getAttribute("href"));
    }
    fireEvent.click(screen.getByRole("main"));
    expect(screen.queryByRole("menu")).toBeNull();
  }
});

it("starts on the prepaint theme and persists the pressed state through both changes", () => {
  document.documentElement.dataset.theme = "dark";
  render(<SiteHeader />);
  const toggle = screen.getByRole("button", { name: "Dark mode" });
  expect(toggle.getAttribute("aria-pressed")).toBe("true");
  for (const theme of ["light", "dark"]) {
    fireEvent.click(toggle);
    expect(localStorage.getItem("theme")).toBe(theme);
    expect(document.documentElement.dataset.theme).toBe(theme);
    expect(toggle.getAttribute("aria-pressed")).toBe(String(theme === "dark"));
  }
});

it("applies the selected theme even when storage is blocked", () => {
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("Blocked"); });
  render(<SiteHeader />);
  fireEvent.click(screen.getByTestId("theme-toggle"));
  expect(document.documentElement.dataset.theme).toBe("dark");
});

it("connects the supplied coordinates in reading order with the selected token", () => {
  render(<PathLine label="Reading order" color="--acc" points={[[6, 5], [6, 60], [32, 5], [32, 60]]} />);
  const line = screen.getByRole("img", { name: "Reading order" });
  expect(line.getAttribute("stroke")).toBe("var(--acc)");
  expect(line.querySelector("path")?.getAttribute("d")).toBe("M6 5 L6 60 L32 5 L32 60");
});

it("exposes only the final statistic to assistive technology", () => {
  render(<Stat label="Reading path score" value={0.974} decimals={3} />);
  expect(screen.getAllByText("0.974").filter((n) => !n.closest('[aria-hidden="true"]'))).toHaveLength(1);
});
