// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { animate } from "motion/react";
import { useEffect, useRef, type ReactNode } from "react";
import { useEntrance } from "./useEntrance";
import "./Stat.css";

interface StatProps {
  value: number;
  label: ReactNode;
  decimals?: number;
  suffix?: string;
}

export function Stat({ value, label, decimals = 0, suffix = "" }: StatProps) {
  const number = useRef<HTMLSpanElement>(null);
  const { instant, visible } = useEntrance(number);
  const final = value.toFixed(decimals);

  useEffect(() => {
    const element = number.current;
    if (!element || instant || !visible) return;
    const animation = animate(0, value, {
      duration: 0.8, ease: "easeOut",
      onUpdate: (n) => {
        const text = n.toFixed(decimals);
        if (text !== element.textContent) element.textContent = text;
      },
    });
    return () => animation.stop();
  }, [instant, visible, value, decimals]);

  return (
    <div className="rp-stat">
      <strong>
        <span className="rp-sr-only">{final}</span>
        <span className="rp-count" data-final={final} aria-hidden="true">
          <span ref={number}>{instant ? final : 0}</span>
        </span>{suffix}
      </strong>
      <span>{label}</span>
    </div>
  );
}
