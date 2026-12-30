// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useMemo, useSyncExternalStore } from "react";

export function useMedia(query: string) {
  const media = useMemo(() => typeof matchMedia === "function" ? matchMedia(query) : null, [query]);
  return useSyncExternalStore((update) => {
    media?.addEventListener("change", update);
    return () => media?.removeEventListener("change", update);
  }, () => media?.matches ?? false);
}

export function useReducedMotion() {
  return useMedia("(prefers-reduced-motion: reduce)");
}
