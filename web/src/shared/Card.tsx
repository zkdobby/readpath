// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ComponentProps } from "react";
import "./Card.css";

export function Card({ className = "", ...props }: ComponentProps<"div">) {
  return <div className={`rp-card ${className}`} {...props} />;
}
