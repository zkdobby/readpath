// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { motion } from "motion/react";
import { useRef, type ReactNode } from "react";
import { useEntrance } from "./useEntrance";
import "./Reveal.css";

/** Pass each sibling's index to stagger a row without changing its grid structure. */
export function Reveal({ children, className = "", index = 0, stagger = 0.07 }: {
  children: ReactNode; className?: string; index?: number; stagger?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { instant, visible } = useEntrance(ref);
  return (
    <motion.div ref={ref} className={`rp-reveal ${className}`} initial={false}
      animate={visible ? { opacity: 1, y: 0 } : { opacity: 0, y: 12 }}
      transition={instant ? { duration: 0 } : { duration: 0.32, ease: "easeOut", delay: Math.min(index * stagger, 0.35) }}>
      {children}
    </motion.div>
  );
}
