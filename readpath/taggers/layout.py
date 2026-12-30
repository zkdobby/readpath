"""Reference miner: recover the reading path from the page geometry instead of the content stream order.

Steps per page: running headers and page numbers become artifacts; ruled tables and bar charts become
atomic regions; the rest splits into full-width bands and columns (a Manhattan layout), read band by band,
column by column, top to bottom. Lines group into blocks by style and spacing; size and weight give the
heading level; bullets give list items; a paragraph cut by a column or page break is joined again.

``features`` switches parts off so a testnet can run miners of different strength from one code base.
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field

from .. import pdfio
from .common import Glyphs, Node, Path, geometry, paths, write_tagged

ALL = frozenset({"artifacts", "tables", "figures", "columns", "lists", "join"})
BULLET = re.compile(r"^(\u2022|-|\*|\u25cf|\u25aa|\d{1,2}[.)])\s")
PAGENUM = re.compile(r"^(page\s+\d+(\s+of\s+\d+)?|-?\s*\d+\s*-?|\d+\s*/\s*\d+)$", re.I)


@dataclass
class Line:
    parts: list[Glyphs]

    @property
    def x0(self) -> float:
        return min(g.x0 for g in self.parts)

    @property
    def x1(self) -> float:
        return max(g.x1 for g in self.parts)

    @property
    def y(self) -> float:
        return self.parts[0].y

    @property
    def size(self) -> float:
        return max(g.size for g in self.parts)

    @property
    def top(self) -> float:
        return max(g.top for g in self.parts)

    @property
    def bottom(self) -> float:
        return min(g.bottom for g in self.parts)

    @property
    def bold(self) -> bool:
        return all(g.bold for g in self.parts)

    @property
    def italic(self) -> bool:
        return all(g.italic for g in self.parts)

    @property
    def text(self) -> str:
        return " ".join(g.text for g in self.parts)

    @property
    def refs(self) -> list[tuple[int, int]]:
        return [g.ref for g in self.parts]


@dataclass
class Region:
    kind: str  # table or figure
    x0: float
    y0: float
    x1: float
    y1: float
    glyphs: list[Glyphs] = field(default_factory=list)
    rows: list[float] = field(default_factory=list)  # horizontal rule y values
    cols: list[float] = field(default_factory=list)  # vertical rule x values
    bars: list[Path] = field(default_factory=list)

    @property
    def top(self) -> float:
        return self.y1

    @property
    def bottom(self) -> float:
        return self.y0

    @property
    def y(self) -> float:
        return self.y1


def _lines(glyphs: list[Glyphs]) -> list[Line]:
    """Join fragments that share a baseline and touch, in reading order left to right."""
    out: list[Line] = []
    for g in sorted(glyphs, key=lambda g: (-round(g.y, 1), g.x0)):
        if out:
            last = out[-1]
            if abs(last.y - g.y) < 0.6 and -1.0 <= g.x0 - last.x1 < 0.6 * g.size and abs(last.size - g.size) < 0.6:
                last.parts.append(g)
                continue
        out.append(Line([g]))
    return out


def _find_tables(ps: list[Path]) -> list[Region]:
    regs = []
    for p in ps:
        if p.kind == "rect" and not p.fill and (p.x1 - p.x0) > 40 and (p.y1 - p.y0) > 14:
            regs.append(Region("table", p.x0, p.y0, p.x1, p.y1))
    for r in regs:
        for p in ps:
            if p.kind != "line" or p.fill:
                continue
            if abs(p.y0 - p.y1) < 0.5 and r.x0 - 1 <= min(p.x0, p.x1) and max(p.x0, p.x1) <= r.x1 + 1 and r.y0 < p.y0 < r.y1:
                r.rows.append(p.y0)
            if abs(p.x0 - p.x1) < 0.5 and r.x0 < p.x0 < r.x1 and r.y0 - 1 <= min(p.y0, p.y1) and max(p.y0, p.y1) <= r.y1 + 1:
                r.cols.append(p.x0)
        r.rows.sort(reverse=True)
        r.cols.sort()
    return regs


def _find_figures(ps: list[Path], glyphs: list[Glyphs]) -> list[Region]:
    bars = [p for p in ps if p.kind == "rect" and p.fill and (p.x1 - p.x0) > 2]
    if not bars:
        return []
    groups: dict[float, list[Path]] = {}
    for b in bars:
        groups.setdefault(round(b.y0, 0), []).append(b)
    regs = []
    for base, gb in groups.items():
        if len(gb) < 2:
            continue
        x0 = min(b.x0 for b in gb)
        x1 = max(b.x1 for b in gb)
        y1 = max(b.y1 for b in gb)
        span = x1 - x0
        reg = Region("figure", x0 - 0.3 * span / len(gb), base - 16, x1 + 0.3 * span / len(gb), y1 + 34, bars=gb)
        regs.append(reg)
    return regs


def _inside(g: Glyphs, r: Region, pad: float = 0.5) -> bool:
    cx = (g.x0 + g.x1) / 2
    return r.x0 - pad <= cx <= r.x1 + pad and r.y0 - pad <= g.y <= r.y1 + pad


def _table_node(r: Region, feats: frozenset) -> Node:
    t = Node("Table")
    gl = r.glyphs
    if r.rows or len(gl) == 0:
        bounds = [r.y1] + r.rows + [r.y0]
        rows = [[g for g in gl if bounds[i + 1] - 0.5 <= g.y <= bounds[i] + 0.5] for i in range(len(bounds) - 1)]
    else:
        rows = [[ln_g for ln_g in ln.parts] for ln in _lines(gl)]
    cols = [r.x0] + r.cols + [r.x1]
    rows = [row for row in rows if row]
    for ri, row in enumerate(rows):
        tr = Node("TR")
        cells: dict[int, list[Glyphs]] = {}
        for g in row:
            cx = (g.x0 + g.x1) / 2
            ci = max(0, min(len(cols) - 2, sum(1 for c in cols[1:-1] if cx > c)))
            cells.setdefault(ci, []).append(g)
        for ci in sorted(cells):
            cg = sorted(cells[ci], key=lambda g: (-round(g.y, 1), g.x0))
            header = ri == 0 and all(g.bold for g in cg)
            rowhead = ci == 0 and ri > 0 and all(g.bold for g in cg)
            if header:
                tr.kids.append(Node("TH", ops=[g.ref for g in cg], scope="Column" if "tables" in feats else None))
            elif rowhead:
                tr.kids.append(Node("TH", ops=[g.ref for g in cg], scope="Row" if "tables" in feats else None))
            else:
                tr.kids.append(Node("TD", ops=[g.ref for g in cg]))
        t.kids.append(tr)
    return t


def _figure_node(r: Region) -> Node:
    gl = sorted(r.glyphs, key=lambda g: (-round(g.y, 1), g.x0))
    base = min(b.y0 for b in r.bars)
    title = " ".join(g.text for g in gl if g.bold and g.y > max(b.y1 for b in r.bars))
    values, labels = [], []
    for g in gl:
        if g.y < base:
            labels.append(g)
        elif not g.bold:
            values.append(g)
    pairs = []
    for b in sorted(r.bars, key=lambda b: b.x0):
        cx = (b.x0 + b.x1) / 2
        lab = min(labels, key=lambda g: abs((g.x0 + g.x1) / 2 - cx), default=None)
        val = min(values, key=lambda g: abs((g.x0 + g.x1) / 2 - cx) + abs(g.y - b.y1), default=None)
        if lab is not None and val is not None:
            pairs.append((lab.text, val.text))

    def num(s: str) -> float:
        try:
            return float(s.replace(",", ""))
        except ValueError:
            return float("-inf")

    alt = f"Bar chart: {title}." if title else "Bar chart."
    if pairs:
        top = max(pairs, key=lambda p: num(p[1]))
        alt += f" Highest is {top[0]} at {top[1]}. " + "; ".join(f"{a} {b}" for a, b in pairs) + "."
    return Node("Figure", ops=[g.ref for g in gl], alt=alt)


def _gutters(items: list) -> list[tuple[float, float]]:
    """Vertical white runs that almost no item crosses: the gaps between columns."""
    lo = int(min(it.x0 for it in items))
    hi = int(max(it.x1 for it in items)) + 1
    cov = [0] * (hi - lo + 1)
    for it in items:
        for x in range(max(0, int(it.x0) - lo), min(len(cov), int(it.x1) - lo + 1)):
            cov[x] += 1
    thresh = max(2, int(0.08 * len(items)))
    out, start = [], None
    for i, c in enumerate(cov):
        if c <= thresh and start is None:
            start = i
        elif c > thresh and start is not None:
            if i - start >= 8 and start > 0:
                out.append((lo + start, lo + i))
            start = None
    return out


def _page_order(items: list, width_hint: float, feats: frozenset) -> list[list]:
    """Return columns (lists of items) in reading order for one page."""
    if not items:
        return []
    if "columns" not in feats:
        return [sorted(items, key=lambda it: (-it.top, it.x0))]
    gutters = _gutters(items)

    def crosses(it) -> bool:
        return any(it.x0 < g1 - 2 and it.x1 > g0 + 2 for g0, g1 in gutters)

    wide = sorted([it for it in items if crosses(it)], key=lambda it: -it.top)
    narrow = [it for it in items if not crosses(it)]
    bounds = [float("-inf")] + [(g0 + g1) / 2 for g0, g1 in gutters] + [float("inf")]
    out: list[list] = []
    cuts = [(w.top + w.bottom) / 2 for w in wide]
    edges = [float("inf")] + cuts + [float("-inf")]
    for i in range(len(edges) - 1):
        upper, lower = edges[i], edges[i + 1]
        members = [it for it in narrow if lower < (it.top + it.bottom) / 2 <= upper]
        for c in range(len(bounds) - 1):
            col = [it for it in members if bounds[c] <= (it.x0 + it.x1) / 2 < bounds[c + 1]]
            if col:
                out.append(sorted(col, key=lambda it: (-it.top, it.x0)))
        if i < len(wide):
            out.append([wide[i]])
    return out


def plan(pdf, features: frozenset = ALL) -> tuple[Node, set]:
    feats = features
    pages = geometry(pdf)
    allg = [g for row in pages for g in row]
    body = statistics.median([g.size for g in allg]) if allg else 10.0
    artifacts: set[tuple[int, int]] = set()
    doc = Node("Document")
    flow: list = []  # items across pages in reading order, with column breaks marked
    for pno, glyphs in enumerate(pages):
        try:
            box = [float(v) for v in pdf.pages[pno].mediabox]
        except Exception:
            box = [0, 0, 612, 792]
        ph = box[3] - box[1]
        keep = []
        for g in glyphs:
            band = g.y > box[1] + ph - 0.065 * ph or g.y < box[1] + 0.062 * ph
            if "artifacts" in feats and band and (g.size <= body * 0.95 or PAGENUM.match(g.text.strip())):
                artifacts.add(g.ref)
            else:
                keep.append(g)
        ps = paths(pdf, pno) if ("tables" in feats or "figures" in feats) else []
        regions: list[Region] = []
        if "tables" in feats:
            regions += _find_tables(ps)
        if "figures" in feats:
            regions += _find_figures(ps, keep)
        rest = []
        for g in keep:
            reg = next((r for r in regions if _inside(g, r)), None)
            (reg.glyphs.append(g) if reg else rest.append(g))
        regions = [r for r in regions if r.glyphs]
        for r in regions:
            if r.kind == "figure":
                r.x0 = min([r.x0] + [g.x0 for g in r.glyphs])
                r.x1 = max([r.x1] + [g.x1 for g in r.glyphs])
        items: list = _lines(rest) + regions
        for col in _page_order(items, box[2] - box[0], feats):
            flow.append(("break", pno))
            flow.extend(col)

    widest: dict[int, float] = {}
    for it in flow:
        if isinstance(it, Line):
            k = round(it.x0)
            widest[k] = max(widest.get(k, 0.0), it.x1 - it.x0)

    def col_width(line: Line) -> float:
        return max(widest.get(round(line.x0) + d, 0.0) for d in (-1, 0, 1)) or (line.x1 - line.x0)

    lists = "lists" in feats
    cur: Node | None = None
    list_node: Node | None = None
    list_x = 0.0
    prev: Line | None = None
    pending_break = False
    for it in flow:
        if isinstance(it, tuple):
            pending_break = True
            continue
        if isinstance(it, Region):
            doc.kids.append(_table_node(it, feats) if it.kind == "table" else _figure_node(it))
            cur, list_node, prev, pending_break = None, None, None, False
            continue
        ln: Line = it
        ratio = ln.size / body if body else 1.0
        if ratio >= 1.6:
            role = "H1"
        elif ratio >= 1.25:
            role = "H2"
        elif ln.bold and ratio >= 1.04:
            role = "H3"
        else:
            role = "P"
        bullet = lists and role == "P" and BULLET.match(ln.text) is not None
        joinable = False
        if prev is not None and cur is not None:
            same_style = abs(prev.size - ln.size) < 0.3 and prev.bold == ln.bold and prev.italic == ln.italic
            base = "P" if cur.role == "LBody" else cur.role
            if pending_break:
                full = (prev.x1 - prev.x0) > 0.88 * col_width(prev)
                joinable = "join" in feats and same_style and role == "P" and base == "P" and full and not bullet
            else:
                step = prev.y - ln.y
                joinable = same_style and 0 < step <= 1.42 * ln.size + 0.5 and not bullet and role == base
                if cur.role == "LBody" and ln.x0 < list_x - 0.5:
                    joinable = False
        if joinable:
            cur.ops.extend(ln.refs)
        elif bullet:
            if list_node is None:
                list_node = Node("L")
                doc.kids.append(list_node)
            cur = Node("LBody", ops=list(ln.refs))
            list_node.kids.append(Node("LI", kids=[cur]))
            list_x = ln.x0 + 2
        else:
            list_node = None
            cur = Node(role, ops=list(ln.refs))
            doc.kids.append(cur)
        prev = ln
        pending_break = False
    return doc, artifacts


def tag(data: bytes, lang: str = "en-US", features: frozenset = ALL) -> bytes:
    pdf = pdfio.open_pdf(data)
    doc, arts = plan(pdf, features)
    return write_tagged(data, doc, arts, lang=lang)
