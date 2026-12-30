// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { Box, Utterance } from "../shared/types";

type Size = readonly [number, number];

/** PDF boxes start at the bottom left. The image and SVG start at the top left. */
export function boxCenter([left, bottom, right, top]: Box, [w, h]: Size, [width, height]: Size) {
  return { x: ((left + right) / 2 / w) * width, y: ((h - (bottom + top) / 2) / h) * height };
}

export function buildPath(lines: Utterance[], page: number, size: Size, image: Size) {
  const points: { x: number; y: number; index: number; distance: number }[] = [];
  let distance = 0;
  lines.forEach((line, index) => {
    const box = line.boxes[0];
    if (line.page !== page || !Array.isArray(box) || box.length !== 4 || !box.every(Number.isFinite)) return;
    const { x, y } = boxCenter(box, size, image);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const previous = points.at(-1);
    if (previous) distance += Math.hypot(x - previous.x, y - previous.y);
    points.push({ x, y, index, distance });
  });
  const d = points.map(({ x, y }, i) => `${i ? "L" : "M"}${x} ${y}`).join(" ");
  return { d, points, distance };
}
