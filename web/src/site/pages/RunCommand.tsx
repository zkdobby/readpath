// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useEffect, useRef, useState } from "react";
import { Button } from "../../shared/Button";

export function RunCommand({ label, command }: { label: string; command: string }) {
  const code = useRef<HTMLElement>(null);
  const [status, setStatus] = useState("");
  const copied = status === "Copied";

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setStatus(""), 2200);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(command);
      setStatus("Copied");
    } catch {
      if (code.current) window.getSelection()?.selectAllChildren(code.current);
      setStatus("Clipboard unavailable. Copy the selected command manually.");
    }
  }

  return (
    <div className="net-command">
      <div>
        <strong>{label}</strong>
        <Button variant="secondary" aria-label={`Copy ${label} command`} onClick={copy}>
          {copied ? <span className="net-copied">Copied</span> : "Copy"}
        </Button>
      </div>
      <pre><code ref={code}>{command.split(/(--[\w-]+)/).map((piece, i) =>
        piece.startsWith("--") ? <span key={i}>{piece}</span> : piece
      )}</code></pre>
      <span role="status" className={copied ? "rp-sr-only" : undefined}>{status}</span>
    </div>
  );
}
