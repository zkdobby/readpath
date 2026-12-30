"""Readpath gateway: the HTTP API behind the web app.

    READPATH_MODE=local uvicorn gateway.app:app --port 8787          # reference miners in process
    READPATH_MODE=subnet READPATH_STATE=state/validator READPATH_WALLET=bitnet_owner \
        READPATH_HOTKEY=rp_validator READPATH_NETUID=N uvicorn gateway.app:app --port 8787

Routes (all JSON unless noted):
    GET  /api/health
    GET  /api/samples
    GET  /api/samples/{id}                 untagged sample: reading before, page sizes
    POST /api/samples/{id}/remediate       run the sample through the miners, with its score
    POST /api/remediate                    body: application/pdf, up to 8 MB
    GET  /api/jobs/{job}/pages/{n}.png     page image of a job's document
    GET  /api/jobs/{job}/tagged.pdf        the chosen tagged file
    GET  /api/subnet                       leaderboard, weights and recent tasks from the validator
    GET  /api/tasks/{task_id}              one scored testnet task with both readings
    GET  /api/tasks/{task_id}/{which}.pdf  which = in | out
"""

from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from readpath import __version__, limits, pdfio, service
from readpath.docgen import make_task

MODE = os.environ.get("READPATH_MODE", "local")
STATE = Path(os.environ.get("READPATH_STATE", "state/validator"))
NETUID = int(os.environ.get("READPATH_NETUID", "0") or 0)
ORIGINS = [o for o in os.environ.get("READPATH_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o]
TOP_K = 3
JOB_ID = re.compile(r"^[A-Za-z0-9_-]{16,40}$")
TASK_ID = re.compile(r"^[a-f0-9]{24}$")
SAMPLE_ID = re.compile(r"^[a-z0-9-]{3,40}$")

app = FastAPI(title="Readpath gateway", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["GET", "POST"],
                   allow_headers=["content-type"], max_age=600)


class Jobs:
    def __init__(self, cap: int = 64):
        self.cap = cap
        self.items: OrderedDict[str, dict] = OrderedDict()
        self.lock = threading.Lock()

    def put(self, data: dict) -> str:
        jid = secrets.token_urlsafe(18)
        with self.lock:
            self.items[jid] = data
            while len(self.items) > self.cap:
                self.items.popitem(last=False)
        return jid

    def get(self, jid: str) -> dict | None:
        with self.lock:
            return self.items.get(jid)


JOBS = Jobs()
_hits: dict[str, deque] = {}
_hits_lock = threading.Lock()


def limited(request: Request, per_10min: int = 30) -> bool:
    ip = request.client.host if request.client else "?"
    now = time.monotonic()
    with _hits_lock:
        q = _hits.setdefault(ip, deque())
        while q and now - q[0] > 600:
            q.popleft()
        if len(q) >= per_10min:
            return True
        q.append(now)
        if len(_hits) > 10_000:
            _hits.clear()
    return False


def _reference_miners():
    from readpath.taggers import baseline, layout

    book = _book().get("miners", {})
    # measured mean lift over the baseline on 200 tasks (docs/bench.json), used when no validator state exists
    default_lift = {"naive": 0.0, "layout": 0.089, "plus": 0.296}

    def wrap(uid, name, fn):
        rank = float(next((m.get("ema", 0.0) for m in book.values() if m.get("strategy") == f"readpath-{name}"),
                          default_lift[name]))

        def run(data: bytes) -> service.MinerResult:
            t0 = time.monotonic()
            try:
                out = fn(data)
                return service.MinerResult(uid, f"reference-{name}", f"readpath-{name}", out, time.monotonic() - t0,
                                           rank=rank)
            except Exception as exc:
                return service.MinerResult(uid, f"reference-{name}", f"readpath-{name}", None, time.monotonic() - t0,
                                           f"failed: {type(exc).__name__}", rank=rank)
        return run

    return [wrap(1, "naive", baseline.tag),
            wrap(2, "layout", lambda d: layout.tag(d, features=frozenset({"columns", "lists", "join"}))),
            wrap(3, "plus", layout.tag)]


def _subnet_miners():
    """Top miners by moving average from the validator's book, queried with the validator hotkey."""
    import bittensor as bt

    from neurons.validator import Target, query
    from readpath import chain, protocol

    book = _book()
    wallet = bt.Wallet(name=os.environ["READPATH_WALLET"], hotkey=os.environ["READPATH_HOTKEY"])
    snap = chain.snapshot(bt.Subtensor(os.environ.get("READPATH_NETWORK", "test")), NETUID)
    ranked = sorted(((m.get("ema", 0.0), int(uid)) for uid, m in book.get("miners", {}).items()), reverse=True)
    peers = {p.uid: p for p in snap.peers if p.ip and p.port}
    out = []
    for ema, uid in ranked:
        p = peers.get(uid)
        if p is None:
            continue
        target = Target(uid, p.hotkey, protocol.axon_url(p.ip, p.port))

        def run(data: bytes, target=target, ema=ema) -> service.MinerResult:
            req = protocol.RemediateRequest(secrets.token_hex(12), data)
            pdf, latency, note = query(wallet, target, req, limits.MINER_TIMEOUT_S)
            return service.MinerResult(target.uid, target.hotkey, note if pdf else "", pdf, latency,
                                       "" if pdf else note, rank=ema)
        out.append(run)
        if len(out) >= TOP_K:
            break
    return out


def miners():
    if MODE == "subnet":
        try:
            found = _subnet_miners()
            if found:
                return found, "subnet"
        except Exception:
            pass
    return _reference_miners(), "reference"


def _book() -> dict:
    p = STATE / "book.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def _finish(data: bytes, result: dict, source: str) -> dict:
    tagged = result.pop("tagged_pdf", None)
    jid = JOBS.put({"pdf": data, "tagged": tagged, "pages": None})
    result["job"] = jid
    result["source"] = source
    result["tagged_url"] = f"/api/jobs/{jid}/tagged.pdf" if tagged else None
    result["page_urls"] = [f"/api/jobs/{jid}/pages/{i}.png" for i in range(result["pages"])]
    return result


@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__, "mode": MODE, "netuid": NETUID or None}


@app.get("/api/samples")
def samples():
    return {"samples": service.sample_list()}


@app.get("/api/samples/{sid}")
def sample(sid: str):
    if not SAMPLE_ID.match(sid) or sid not in service.SAMPLES:
        return JSONResponse({"error": "unknown sample"}, status_code=404)
    t = make_task(service.SAMPLES[sid], max_pages=2)
    jid = JOBS.put({"pdf": t.pdf, "tagged": None, "pages": None})
    return {"id": sid, "title": t.truth["title"], "pages": t.truth["pages"], "job": jid,
            "page_urls": [f"/api/jobs/{jid}/pages/{i}.png" for i in range(t.truth["pages"])],
            "before": service.reading_with_boxes(t.pdf)}


@app.post("/api/samples/{sid}/remediate")
def sample_remediate(sid: str, request: Request):
    if not SAMPLE_ID.match(sid) or sid not in service.SAMPLES:
        return JSONResponse({"error": "unknown sample"}, status_code=404)
    if limited(request):
        return JSONResponse({"error": "too many requests, try again in a few minutes"}, status_code=429)
    t = make_task(service.SAMPLES[sid], max_pages=2)
    ms, source = miners()
    res = service.remediate(t.pdf, ms, truth=t.truth)
    return _finish(t.pdf, res, source)


@app.post("/api/remediate")
async def remediate(request: Request):
    if limited(request, per_10min=12):
        return JSONResponse({"error": "too many requests, try again in a few minutes"}, status_code=429)
    size = int(request.headers.get("content-length") or 0)
    if size > limits.MAX_PDF_BYTES:
        return JSONResponse({"error": "file is larger than 8 MB"}, status_code=413)
    data = await request.body()
    if len(data) > limits.MAX_PDF_BYTES:
        return JSONResponse({"error": "file is larger than 8 MB"}, status_code=413)
    try:
        clean = pdfio.normalise_upload(data)
        pdfio.doc_text_ops(pdfio.open_pdf(clean))
    except pdfio.PdfError as exc:
        return JSONResponse({"error": f"this file cannot be read: {exc}"}, status_code=422)
    ms, source = miners()
    res = service.remediate(clean, ms)
    return _finish(clean, res, source)


@app.get("/api/jobs/{jid}/pages/{n}.png")
def job_page(jid: str, n: int):
    job = JOBS.get(jid) if JOB_ID.match(jid) else None
    if job is None or not 0 <= n < limits.RENDER_MAX_PAGES:
        return Response(status_code=404)
    if job["pages"] is None:
        job["pages"] = service.render_pages(job["pdf"], scale=1.5)
    if n >= len(job["pages"]):
        return Response(status_code=404)
    return Response(job["pages"][n], media_type="image/png", headers={"cache-control": "private, max-age=600"})


@app.get("/api/jobs/{jid}/tagged.pdf")
def job_tagged(jid: str):
    job = JOBS.get(jid) if JOB_ID.match(jid) else None
    if job is None or not job.get("tagged"):
        return Response(status_code=404)
    return Response(job["tagged"], media_type="application/pdf",
                    headers={"content-disposition": 'attachment; filename="readpath-tagged.pdf"'})


@app.get("/api/subnet")
def subnet():
    book = _book()
    if not book:
        return {"live": False, "netuid": NETUID or None, "miners": [], "recent": [], "weights_log": []}
    last_w = (book.get("weights_log") or [{}])[-1].get("weights", {})
    miners_out = []
    for uid, m in sorted(book.get("miners", {}).items(), key=lambda kv: -kv[1].get("ema", 0.0)):
        miners_out.append({"uid": int(uid), "hotkey": m["hotkey"], "strategy": m.get("strategy", ""),
                           "ema": m.get("ema", 0.0), "tasks": m.get("tasks", 0), "last_score": m.get("last_score"),
                           "last_baseline": m.get("last_baseline"), "weight": last_w.get(str(uid), 0.0),
                           "history": m.get("history", [])[-20:]})
    recent = [{k: r.get(k) for k in ("task_id", "round", "block", "uid", "kind", "pages", "columns", "modes", "score",
                                     "baseline", "gate", "reason", "latency", "strategy", "at")}
              for r in reversed(book.get("recent", [])[-30:])]
    return {"live": True, "netuid": book.get("netuid"), "network": book.get("network"), "block": book.get("block"),
            "validator": book.get("validator"), "round": book.get("round"), "updated_at": book.get("updated_at"),
            "neurons": book.get("neurons", []), "miners": miners_out, "recent": recent,
            "weights_log": book.get("weights_log", [])[-10:]}


@app.get("/api/tasks/{task_id}")
def task(task_id: str):
    if not TASK_ID.match(task_id):
        return JSONResponse({"error": "bad task id"}, status_code=400)
    base = STATE / "tasks" / task_id
    try:
        row = json.loads(Path(f"{base}.json").read_text())
        pdf_in = Path(f"{base}.in.pdf").read_bytes()
    except (OSError, ValueError):
        return JSONResponse({"error": "task not kept"}, status_code=404)
    out_p = Path(f"{base}.out.pdf")
    row.pop("truth", None)
    jid = JOBS.put({"pdf": pdf_in, "tagged": out_p.read_bytes() if out_p.exists() else None, "pages": None})
    row["before"] = service.reading_with_boxes(pdf_in)
    row["after"] = service.reading_with_boxes(out_p.read_bytes()) if out_p.exists() and row.get("gate") else None
    row["page_urls"] = [f"/api/jobs/{jid}/pages/{i}.png" for i in range(row.get("pages", 1))]
    row["tagged_url"] = f"/api/jobs/{jid}/tagged.pdf" if out_p.exists() else None
    return row


@app.get("/api/tasks/{task_id}/{which}.pdf")
def task_pdf(task_id: str, which: str):
    if not TASK_ID.match(task_id) or which not in ("in", "out"):
        return Response(status_code=404)
    p = STATE / "tasks" / f"{task_id}.{which}.pdf"
    if not p.exists():
        return Response(status_code=404)
    return Response(p.read_bytes(), media_type="application/pdf")
