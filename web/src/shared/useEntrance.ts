// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useInView } from "motion/react";
import type { RefObject } from "react";
import { useReducedMotion } from "./useMedia";

/** Never hide content if the browser cannot report when it comes into view. */
export function useEntrance(ref: RefObject<Element | null>) {
  const instant = useReducedMotion() || typeof IntersectionObserver === "undefined";
  const entered = useInView(ref, { once: true, initial: instant });
  return { instant, visible: instant || entered };
}
