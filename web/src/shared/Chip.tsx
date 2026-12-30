// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ComponentProps } from "react";
import "./Chip.css";

type ChipProps = ComponentProps<"span"> & { tone?: "neutral" | "accent" | "good" | "bad" };

export function Chip({ tone = "neutral", className = "", ...props }: ChipProps) {
  return <span className={`rp-chip rp-chip-${tone} ${className}`} {...props} />;
}
