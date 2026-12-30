// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useEffect, useRef, useState } from "react";
import { Button } from "../../shared/Button";
import { Card } from "../../shared/Card";

// Only the fixed JSON and shell examples on this page. Keep every token a React text node.
function highlight(text: string) {
  const tokens = /("[^"]*"|#[^\n]*|<[^>]*>|--?[\w-]+|\b[A-Z_]+(?==)|\b(?:git|cd|uv|python|btcli|uvicorn|npm|\d+)\b)/g;
  return text.split(tokens).map((token, i, parts) => {
    if (i % 2 === 0) return token;
    const type = token.startsWith("#") ? "comment"
      : token.startsWith("<") || (token.startsWith('"') && !parts[i + 1]?.startsWith(":")) ? "value" : "name";
    return <span className={`docs-${type}`} key={i}>{token}</span>;
  });
}

export function DocsCode({ label, text }: { label: string; text: string }) {
  const code = useRef<HTMLElement>(null);
  const [status, setStatus] = useState("");
  useEffect(() => {
    if (!status) return;
    const timer = window.setTimeout(() => setStatus(""), 4000);
    return () => window.clearTimeout(timer);
  }, [status]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("Copied");
    } catch {
      if (code.current) window.getSelection()?.selectAllChildren(code.current);
      setStatus("Use your device’s copy command to copy the selected text.");
    }
  }

  return (
    <Card className="docs-code">
      <div>
        <strong>{label}</strong>
        <Button variant="ghost" onClick={copy} aria-label={`Copy ${label}`}>
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
            <rect x="6" y="6" width="10" height="10" rx="2" />
            <path d="M3.5 12H3a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v.5" />
          </svg>
          {status === "Copied" ? status : "Copy"}
        </Button>
      </div>
      <span role="status" className={status === "Copied" ? "rp-sr-only" : undefined}>{status}</span>
      <pre><code ref={code}>{highlight(text)}</code></pre>
    </Card>
  );
}
