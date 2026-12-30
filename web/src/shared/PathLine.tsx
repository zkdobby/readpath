// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef } from "react";
import { useEntrance } from "./useEntrance";
import "./PathLine.css";

interface PathLineProps {
  points: readonly (readonly [number, number])[];
  color?: "--path" | "--acc" | "--ink" | "--bad" | "--good";
  viewBox?: string;
  className?: string;
  label?: string;
  duration?: number;
}

export function PathLine({ points, color = "--path", viewBox = "0 0 100 100", className = "", label,
  duration = 1.2 }: PathLineProps) {
  const ref = useRef<SVGSVGElement>(null);
  const { instant, visible } = useEntrance(ref);
  const d = points.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join(" ");
  return (
    <svg ref={ref} className={`rp-path ${className}`} viewBox={viewBox} fill="none" stroke={`var(${color})`}
      role={label ? "img" : undefined} aria-label={label} aria-hidden={!label}>
      {d && <motion.path d={d} initial={false} animate={{ pathLength: visible ? 1 : 0 }}
        transition={{ duration: instant ? 0 : duration, ease: "easeInOut" }} />}
    </svg>
  );
}
