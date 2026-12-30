"""The free baseline: tag in content stream order, the way basic auto-taggers do.

Validators run this on every task. A miner earns only for the reading path it gets right beyond it.
Headings come from font size, paragraphs from line spacing, and nothing is an artifact, a table or a figure.
"""

from __future__ import annotations

import statistics

from .. import pdfio
from .common import Glyphs, Node, geometry, write_tagged


def _role(g: Glyphs, body: float) -> str:
    ratio = g.size / body if body else 1.0
    if ratio >= 1.6:
        return "H1"
    if ratio >= 1.25:
        return "H2"
    if g.bold and ratio >= 1.04:
        return "H3"
    return "P"


def plan(pages: list[list[Glyphs]]) -> Node:
    allg = [g for row in pages for g in row]
    body = statistics.median([g.size for g in allg]) if allg else 10.0
    doc = Node("Document")
    cur: Node | None = None
    prev: Glyphs | None = None
    for g in allg:
        role = _role(g, body)
        same = (prev is not None and cur is not None and cur.role == role and prev.op.page == g.op.page
                and abs(prev.size - g.size) < 0.3 and 0 < prev.y - g.y <= 1.9 * g.size and abs(prev.x0 - g.x0) < 40)
        same_line = prev is not None and cur is not None and abs(prev.y - g.y) < 0.5 and 0 <= g.x0 - prev.x1 < 0.6 * g.size
        if not (same or same_line):
            cur = Node(role)
            doc.kids.append(cur)
        cur.ops.append(g.ref)
        prev = g
    return doc


def tag(data: bytes, lang: str = "en-US") -> bytes:
    pdf = pdfio.open_pdf(data)
    return write_tagged(data, plan(geometry(pdf)), set(), lang=lang)
