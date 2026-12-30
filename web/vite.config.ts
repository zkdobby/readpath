// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv, type Plugin } from "vite";

/** Static pages of the landing site; each folder holds an index.html that loads src/site/main.tsx. */
export const SITE_PAGES = ["how", "pricing", "miners", "validators", "scoring", "docs", "roadmap"];

/** Production builds get a strict CSP: scripts by hash, connections only to the API origin. */
function csp(apiOrigin: string): Plugin {
  return {
    name: "readpath-csp",
    apply: "build",
    transformIndexHtml: {
      order: "post",
      handler(html) {
        const hashes: string[] = [];
        html.replace(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g, (_m, body: string) => {
          hashes.push(`'sha256-${createHash("sha256").update(body).digest("base64")}'`);
          return "";
        });
        const api = apiOrigin ? ` ${apiOrigin}` : "";
        const policy = [
          "default-src 'none'",
          `script-src 'self' ${hashes.join(" ")}`.trim(),
          "style-src 'self'",
          `img-src 'self' data: blob:${api}`,
          "font-src 'self' data:",
          `connect-src 'self'${api}`,
          "manifest-src 'self'",
          "base-uri 'none'",
          "form-action 'none'",
          "object-src 'none'",
        ].join("; ");
        return html.replace("<head>", `<head>\n    <meta http-equiv="Content-Security-Policy" content="${policy}">`);
      },
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  const base = env.VITE_API_BASE ?? "";
  // VITE_API_ORIGINS adds origins to the CSP (the publisher sets https://*.trycloudflare.com)
  const extra = (env.VITE_API_ORIGINS ?? "").split(/\s+/).filter((o) => /^https:\/\/[a-z0-9.*-]+$/.test(o));
  const apiOrigin = [base.startsWith("http") ? new URL(base).origin : "", ...extra].filter(Boolean).join(" ");
  return {
    plugins: [react(), csp(apiOrigin)],
    build: {
      target: "es2022",
      sourcemap: false,
      rollupOptions: {
        input: Object.fromEntries(
          ["", ...SITE_PAGES, "app"].map((p) => [p || "home", resolve(import.meta.dirname, p ? `${p}/index.html` : "index.html")]),
        ),
      },
    },
    test: {
      environment: "jsdom",
      include: ["src/**/*.test.{ts,tsx}"],
    },
  };
});
