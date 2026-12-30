// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
// Fails the build when a built page lacks the CSP meta or carries an inline script the CSP does not hash.
import { createHash } from "node:crypto";
import { readFileSync, existsSync } from "node:fs";

const pages = ["dist/index.html", "dist/app/index.html", ...["how", "pricing", "miners", "validators", "scoring", "docs", "roadmap"].map((p) => `dist/${p}/index.html`)];
let bad = 0;
for (const p of pages) {
  if (!existsSync(p)) { console.error(`FAIL ${p} missing`); bad++; continue; }
  const html = readFileSync(p, "utf8");
  const meta = html.match(/<meta http-equiv="Content-Security-Policy" content="([^"]+)">/);
  if (!meta) { console.error(`FAIL ${p} has no CSP meta`); bad++; continue; }
  const policy = meta[1];
  for (const need of ["default-src 'none'", "object-src 'none'", "base-uri 'none'"]) {
    if (!policy.includes(need)) { console.error(`FAIL ${p} CSP lacks ${need}`); bad++; }
  }
  for (const m of html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)) {
    const h = `'sha256-${createHash("sha256").update(m[1]).digest("base64")}'`;
    if (!policy.includes(h)) { console.error(`FAIL ${p} inline script not hashed`); bad++; }
  }
  if (!bad) console.log(`PASS ${p}`);
}
if (!existsSync("dist/_headers")) { console.error("FAIL dist/_headers missing"); bad++; }
process.exit(bad ? 1 : 0);
