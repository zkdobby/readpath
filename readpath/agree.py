"""Customer files have no answer key. The subnet sends each one to several top miners, keeps the outputs
that pass the gate and measures how much they agree. The output that agrees most with the others is
returned; pages where the miners disagree are flagged for a person to check.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import pdfio
from .reader import read_structure
from .score import order_score

FLAG_BELOW = 0.85


@dataclass
class Reading:
    sequence: list  # text operator keys in heard order
    roles: dict  # key -> role
    pages: dict  # key -> page


def reading(data: bytes) -> Reading:
    pdf = pdfio.open_pdf(data)
    ops = pdfio.doc_text_ops(pdf)
    read = read_structure(pdf)
    by_mc: dict = {}
    for row in ops:
        for op in row:
            if op.mcid is not None and not op.artifact:
                by_mc.setdefault((op.page, op.mcid), []).append(op)
    seq, roles, pages = [], {}, {}
    for lf in read.leaves:
        for op in by_mc.get((lf.page, lf.mcid), []):
            seq.append(op.key)
            roles.setdefault(op.key, "Figure" if lf.figure is not None else lf.role)
            pages[op.key] = op.page
    return Reading(seq, roles, pages)


def agreement(a: Reading, b: Reading, page: int | None = None) -> float:
    sa = [k for k in a.sequence if page is None or a.pages.get(k) == page]
    sb = [k for k in b.sequence if page is None or b.pages.get(k) == page]
    if not sa and not sb:
        return 1.0
    o1, _, _ = order_score(sa, sb)
    o2, _, _ = order_score(sb, sa)
    keys = set(sa) | set(sb)
    same = sum(1 for k in keys if a.roles.get(k) == b.roles.get(k)) / len(keys)
    return 0.35 * o1 + 0.35 * o2 + 0.3 * same


@dataclass
class Consensus:
    best: int  # index of the chosen output
    mean_agreement: list[float]
    pages: list[dict] = field(default_factory=list)  # {page, confidence, flagged}


def consensus(outputs: list[bytes], npages: int, best: int = 0, peers: list[int] | None = None) -> Consensus:
    """Agreement of the chosen output (the best-ranked miner) with its peers, overall and per page."""
    reads = [reading(o) for o in outputs]
    n = len(reads)
    peers = [j for j in (peers if peers is not None else range(n)) if j != best]
    mean = [1.0 if i == best else round(agreement(reads[best], reads[i]), 3) for i in range(n)]
    if not peers:
        return Consensus(best, mean, [{"page": p, "confidence": None, "flagged": False} for p in range(npages)])
    pages = []
    for p in range(npages):
        vals = [agreement(reads[best], reads[j], page=p) for j in peers]
        conf = sum(vals) / len(vals)
        pages.append({"page": p, "confidence": round(conf, 3), "flagged": conf < FLAG_BELOW})
    return Consensus(best, mean, pages)
