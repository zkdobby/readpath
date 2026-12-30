// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { expect, it } from "vitest";
import { formatWeight, parseSubnetRoute, sparkline } from "../app/subnet/metrics";

it("routes only complete lowercase gateway IDs and leaves the PDF workspace alone", () => {
  const id = "8897e967dc6d797415c3f6b3";
  expect(parseSubnetRoute("#/fix")).toBeNull();
  expect(parseSubnetRoute("")).toBeNull();
  expect(parseSubnetRoute("#/subnet")).toEqual({ page: "subnet" });
  expect(parseSubnetRoute(`#/tasks/${id}`)).toEqual({ page: "task", id });
  for (const bad of ["", "../subnet", id.toUpperCase(), id.slice(1), id + "0", id + "?", id + "%2F", id + "/"]) {
    expect(parseSubnetRoute(`#/tasks/${bad}`)).toEqual({ page: "invalid" });
  }
});

it("keeps a common score scale across miners without losing repeated blocks or single points", () => {
  expect(sparkline([])).toEqual([]);
  expect(sparkline([[1, 0.5, 0.5]])).toEqual([{ block: 1, x: 60, scoreY: 20, baselineY: 20 }]);
  const points = sparkline([[6, 0, 1], [6, 0.75, 0.5], [9, 1, 0]]);
  expect(points.map(p => p.x)).toEqual([2, 60, 118]);
  expect(points.map(p => p.scoreY)).toEqual([38, 11, 2]);
  expect(points.map(p => p.baselineY)).toEqual([2, 20, 38]);
});

it("distinguishes small shares from zero and near-total shares from full weight", () => {
  expect([0, 0.00001, 0.107, 0.89321, 0.99999, 1, Number.NaN].map(formatWeight))
    .toEqual(["0%", "<0.01%", "10.7%", "89.32%", ">99.99%", "100%", "Unavailable"]);
});
