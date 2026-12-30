# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""Record real gateway responses into web/public/fixtures so the app works when the gateway is offline.

    python scripts/make_fixtures.py --api http://127.0.0.1:8787

Every file is a response the gateway actually returned; page images and tagged PDFs are downloaded and the
URLs inside the JSON are rewritten to the fixture paths. ``recorded_at`` says when.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import httpx

OUT = Path(__file__).resolve().parent.parent / "web" / "public" / "fixtures"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://127.0.0.1:8787")
    ap.add_argument("--tasks", type=int, default=3)
    args = ap.parse_args()
    c = httpx.Client(base_url=args.api, timeout=120)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for sub in ("samples", "remediate", "tasks", "pages", "pdf"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)

    def grab(urls: list[str], name: str) -> list[str]:
        out = []
        for i, u in enumerate(urls):
            r = c.get(u)
            r.raise_for_status()
            p = OUT / "pages" / f"{name}-{i}.png"
            p.write_bytes(r.content)
            out.append(f"/fixtures/pages/{p.name}")
        return out

    def grab_pdf(url: str | None, name: str) -> str | None:
        if not url:
            return None
        r = c.get(url)
        r.raise_for_status()
        p = OUT / "pdf" / f"{name}.pdf"
        p.write_bytes(r.content)
        return f"/fixtures/pdf/{p.name}"

    samples = c.get("/api/samples").json()
    samples["recorded_at"] = stamp
    (OUT / "samples.json").write_text(json.dumps(samples, indent=1))
    for s in samples["samples"]:
        sid = s["id"]
        d = c.get(f"/api/samples/{sid}").json()
        d["page_urls"] = grab(d["page_urls"], f"sample-{sid}")
        d["recorded_at"] = stamp
        (OUT / "samples" / f"{sid}.json").write_text(json.dumps(d))
        r = c.post(f"/api/samples/{sid}/remediate").json()
        r["page_urls"] = [f"/fixtures/pages/sample-{sid}-{i}.png" for i in range(len(r["page_urls"]))]
        r["tagged_url"] = grab_pdf(r.get("tagged_url"), f"tagged-{sid}")
        r["recorded_at"] = stamp
        (OUT / "remediate" / f"{sid}.json").write_text(json.dumps(r))
        print("sample", sid, r["status"], r.get("score", {}).get("score"))
    subnet = c.get("/api/subnet").json()
    subnet["recorded_at"] = stamp
    (OUT / "subnet.json").write_text(json.dumps(subnet, indent=1))
    kept = 0
    for row in subnet.get("recent", []):
        if kept >= args.tasks or not re.fullmatch(r"[a-f0-9]{24}", row.get("task_id", "")):
            continue
        r = c.get(f"/api/tasks/{row['task_id']}")
        if r.status_code != 200:
            continue
        d = r.json()
        d["page_urls"] = grab(d["page_urls"], f"task-{row['task_id']}")
        d["tagged_url"] = grab_pdf(d.get("tagged_url"), f"task-{row['task_id']}")
        d["recorded_at"] = stamp
        (OUT / "tasks" / f"{row['task_id']}.json").write_text(json.dumps(d))
        kept += 1
        print("task", row["task_id"], d["score"])


if __name__ == "__main__":
    main()
