// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { expect, it } from "vitest";
import type { Box, Utterance } from "../shared/types";
import { boxCenter, buildPath } from "./readingPath";

it("flips the PDF origin and scales the midpoint independently on each image axis", () => {
  expect(boxCenter([10, 20, 30, 40], [100, 200], [300, 400])).toEqual({ x: 60, y: 340 });
  expect(boxCenter([0, 792, 0, 792], [612, 792], [918, 1188])).toEqual({ x: 0, y: 0 });
});

it("follows first boxes in spoken order and preserves transcript numbers across missing boxes and pages", () => {
  const line = (page: number, ...boxes: Box[]): Utterance => ({
    page, boxes, text: "Heading", spoken: "Heading", role: "H1", scope: null,
  });
  const lines = [line(0, [79, 89, 81, 91], [0, 0, 10, 10]), line(1, [1, 1, 2, 2]), line(0),
    line(0, [19, 89, 21, 91]), line(0, [79, 9, 81, 11])];
  const path = buildPath(lines, 0, [100, 100], [200, 200]);
  expect(path.d).toBe("M160 20 L40 20 L160 180");
  expect(path.points.map(p => p.index)).toEqual([0, 3, 4]);
  expect(path.points.map(p => p.distance)).toEqual([0, 120, 320]);
  expect(buildPath(lines, 2, [100, 100], [200, 200]).d).toBe("");
});
