// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ReactNode } from "react";
import { Button } from "./Button";
import { Card } from "./Card";
import "./ErrorState.css";

interface ErrorStateProps {
  title: string;
  children?: ReactNode;
  onRetry?: () => void;
}

export function ErrorState({ title, children, onRetry }: ErrorStateProps) {
  return (
    <Card className="rp-error" role="alert">
      <h2>{title}</h2>
      {children}
      {onRetry && <Button variant="secondary" onClick={onRetry}>Try again</Button>}
    </Card>
  );
}
