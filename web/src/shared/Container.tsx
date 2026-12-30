// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ComponentProps } from "react";
import "./Container.css";

export function Container({ className = "", ...props }: ComponentProps<"div">) {
  return <div className={`rp-container ${className}`} {...props} />;
}
