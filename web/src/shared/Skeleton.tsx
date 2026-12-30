// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import "./Skeleton.css";

export function Skeleton({ label = "Loading", lines = 3 }: { label?: string; lines?: number }) {
  return (
    <div role="status" className="rp-skeleton">
      <span className="rp-sr-only">{label}</span>
      {Array.from({ length: lines }, (_, i) => <span aria-hidden="true" key={i} />)}
    </div>
  );
}
