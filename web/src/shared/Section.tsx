// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ComponentProps } from "react";
import "./Section.css";

export function Section({ className = "", ...props }: ComponentProps<"section">) {
  return <section className={`rp-section ${className}`} {...props} />;
}
