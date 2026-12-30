// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useState } from "react";
import { PathLine } from "../PathLine";
import type { Box, Reading, Utterance } from "../types";
import "./ReadingOverlay.css";

function boxesFor(line: Utterance) {
  return line.boxes.filter((box: Box) => Array.isArray(box) && box.length === 4 && box.every(Number.isFinite));
}

/** PDF boxes start at the bottom left. Trace the left edge so the line does not cover the words. */
export function ReadingOverlay({ src, alt, reading, page, active, testId }: {
  src: string; alt: string; reading: Reading; page: number; active?: Utterance; testId?: string;
}) {
  const [missing, setMissing] = useState<string>();
  const size = reading.page_sizes[page];
  if (missing === src || !size || !size.every(n => Number.isFinite(n) && n > 0)) {
    return <p role="status">Page preview unavailable. Read the transcript below.</p>;
  }
  const [width, height] = size;
  const viewBox = `0 0 ${width} ${height}`;
  const points = reading.utterances.filter(line => line.page === page).flatMap(boxesFor)
    .map(([left, bottom, , top]) => [Math.max(2, left - 5), height - (bottom + top) / 2] as const);

  return <div className="rp-reading-overlay" data-testid={testId} style={{ aspectRatio: `${width} / ${height}` }}>
    <img src={src} alt={alt} onError={() => setMissing(src)} />
    <PathLine key={page} points={points} viewBox={viewBox} />
    {active?.page === page && <svg aria-hidden="true" viewBox={viewBox}>
      {boxesFor(active).map(([left, bottom, right, top], i) => (
        <rect key={i} x={left} y={height - top} width={Math.max(0, right - left)} height={Math.max(0, top - bottom)}
          fill="var(--path)" fillOpacity="0.35" stroke="var(--path)" />
      ))}
    </svg>}
  </div>;
}
