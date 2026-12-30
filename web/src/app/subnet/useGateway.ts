// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useEffect, useState } from "react";
import type { Loaded } from "../../shared/api";

/** Keep the last successful snapshot on a failed refresh. Route changes discard late responses. */
export function useGateway<T>(load: () => Promise<Loaded<T>>, poll = false) {
  const [snapshot, setSnapshot] = useState<Loaded<T>>();
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    let pending = false;
    let timer: number | undefined;
    async function refresh() {
      if (!active || pending || (poll && document.hidden)) return;
      pending = true;
      try {
        const next = await load();
        if (active) {
          setSnapshot(next);
          setFailed(false);
        }
      } catch {
        if (active) setFailed(true);
      } finally {
        pending = false;
      }
    }
    function schedule() {
      window.clearInterval(timer);
      if (poll && document.hidden) return;
      // Let an immediately unmounted view release its effect before starting a request.
      queueMicrotask(refresh);
      if (poll) timer = window.setInterval(refresh, 30_000);
    }
    schedule();
    if (poll) document.addEventListener("visibilitychange", schedule);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", schedule);
    };
  }, [load, poll, attempt]);

  return { snapshot, failed, retry: () => { setFailed(false); setAttempt(n => n + 1); } };
}
