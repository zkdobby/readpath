// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ReactNode } from "react";
import { Card } from "./Card";
import "./EmptyState.css";

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <Card className="rp-empty" role="status">
      <h2>{title}</h2>
      {children}
    </Card>
  );
}
