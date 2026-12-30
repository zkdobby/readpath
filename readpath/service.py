"""The product side: what the gateway returns to the web app for a sample or an uploaded PDF.

``remediate`` sends a file to several miners (the subnet's top miners, or the three reference strategies when
the gateway runs without a chain), keeps the outputs that pass the visual and text gate, picks the one the
others agree with most and returns both readings with page boxes so the app can draw the reading path.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from dataclasses import dataclass

from . import agree, pdfio
from .docgen import make_task
from .reader import catalog_checks
from .score import gate, score
from .taggers import baseline
from .taggers.common import geometry
from .transcript import read_aloud

# Curated seeds that make good showcase documents (picked by scripts/pick_samples.py)
SAMPLES: dict[str, int] = {
    "budget-red-mesa": 72,
    "minutes-north-haven": 165,
    "notice-north-haven": 76,
    "transit-clearwater": 27,
    "course-elm-creek": 46,
}


@dataclass
class MinerResult:
    uid: int
    hotkey: str
    strategy: str
    pdf: bytes | None
    latency: float
    note: str = ""
    rank: float = 0.0  # the miner's measured lift over the baseline (validator moving average)


def page_sizes(pdf) -> list[list[float]]:
    out = []
    for p in pdf.pages:
        try:
            b = [float(v) for v in p.mediabox]
            out.append([round(b[2] - b[0], 2), round(b[3] - b[1], 2)])
        except Exception:
            out.append([612.0, 792.0])
    return out


def render_pages(data: bytes, scale: float = 1.5, max_pages: int = 12) -> list[bytes]:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(data)
    out = []
    try:
        for i in range(min(len(doc), max_pages)):
            img = doc[i].render(scale=scale).to_pil()
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            out.append(buf.getvalue())
    finally:
        doc.close()
    return out


def reading_with_boxes(data: bytes) -> dict:
    """The transcript plus, for each utterance, the boxes of the text it reads (PDF points, origin bottom left)."""
    pdf = pdfio.open_pdf(data)
    boxes = {}
    for row in geometry(pdf):
        for g in row:
            boxes[g.ref] = [round(g.x0, 1), round(g.bottom, 1), round(g.x1, 1), round(g.top, 1)]
    tr = read_aloud(data)
    for u in tr["utterances"]:
        u["boxes"] = [boxes[tuple(r)] for r in u["refs"] if tuple(r) in boxes][:200]
        del u["refs"]
    tr["page_sizes"] = page_sizes(pdf)
    tr["checks"] = catalog_checks(pdf)
    return tr


def sample_list() -> list[dict]:
    out = []
    for sid, seed in SAMPLES.items():
        t = make_task(seed, max_pages=2)
        out.append({"id": sid, "title": t.truth["title"], "kind": t.truth["kind"], "pages": t.truth["pages"],
                    "columns": t.truth["columns"]})
    return out


def remediate(data: bytes, miners: list[Callable[[bytes], MinerResult]], truth: dict | None = None) -> dict:
    """Run a file through miners and return everything the app shows."""
    src = pdfio.open_pdf(data)
    npages = len(src.pages)
    results = [m(data) for m in miners]
    passed: list[MinerResult] = []
    rows = []
    for r in results:
        ok, reason = False, r.note or "no answer"
        if r.pdf is not None:
            ok, reason, _, _ = gate(data, r.pdf)
        row = {"uid": r.uid, "hotkey": r.hotkey[:8] + "..." + r.hotkey[-4:] if r.hotkey else "", "strategy": r.strategy,
               "latency": round(r.latency, 3), "gate": ok, "reason": reason}
        if truth is not None and ok and r.pdf is not None:
            row["score"] = round(score(data, r.pdf, truth, render=False).score, 4)
        rows.append(row)
        if ok:
            passed.append(r)
    out = {"pages": npages, "miners": rows, "before": reading_with_boxes(data)}
    if truth is not None:
        out["baseline"] = round(score(data, baseline.tag(data), truth, render=False).score, 4)
    if not passed:
        out.update({"status": "failed", "best_uid": None, "after": None, "confidence": []})
        return out
    passed.sort(key=lambda r: -r.rank)
    peers = [i for i, r in enumerate(passed) if i > 0 and r.rank > 0]
    cons = agree.consensus([r.pdf for r in passed], npages, best=0, peers=peers)
    best = passed[0]
    for row in rows:
        idx = next((i for i, r in enumerate(passed) if r.uid == row["uid"]), None)
        row["agreement"] = cons.mean_agreement[idx] if idx is not None else None
    out.update({"status": "done", "best_uid": best.uid, "after": reading_with_boxes(best.pdf),
                "confidence": cons.pages, "tagged_pdf": best.pdf})
    if truth is not None:
        out["score"] = score(data, best.pdf, truth, render=False).as_dict()
    return out
