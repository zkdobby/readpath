"""Lay a document out on pages, then draw it in a seeded order that differs from its reading order.

The validator keeps what this module knows (every line, the unit it belongs to and the order a reader must
hear it in) and sends miners only the untagged PDF. Content stream order is a trap: in most tasks it
interleaves columns, draws tables column by column, puts running headers first or shuffles whole blocks, so
a tagger that follows content order scores low. A share of tasks is drawn in reading order as a control.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from reportlab.pdfbase.pdfmetrics import stringWidth

from .. import pdfio
from .spec import Block, DocSpec, build_spec

PAGE_W, PAGE_H = 612.0, 792.0
FAMILIES = {
    "helvetica": {"body": "Helvetica", "bold": "Helvetica-Bold", "italic": "Helvetica-Oblique"},
    "times": {"body": "Times-Roman", "bold": "Times-Bold", "italic": "Times-Italic"},
}
RES = {"body": "F1", "bold": "F2", "italic": "F3"}
MODES = ("flow", "rows", "colrev", "shuffle", "colmajor")
MODE_WEIGHTS = (0.12, 0.33, 0.2, 0.2, 0.15)
GENERATOR_VERSION = 1


@dataclass
class Line:
    id: int
    page: int
    x: float
    y: float
    style: str
    size: float
    text: str
    unit: int | None
    col: int
    artifact: bool = False
    gray: float = 0.0


@dataclass
class Unit:
    id: int
    role: str
    block: int
    table: int | None = None
    row: int | None = None
    col: int | None = None
    scope: str | None = None
    facts: list[str] = field(default_factory=list)


@dataclass
class Graphic:
    page: int
    ops: str
    owner: str


@dataclass
class Task:
    seed: int
    pdf: bytes
    truth: dict


class _Layout:
    def __init__(self, rng: random.Random, spec: DocSpec, max_pages: int):
        self.r = rng
        self.spec = spec
        self.max_pages = max_pages
        fam = "helvetica" if rng.random() < 0.6 else "times"
        self.fonts = FAMILIES[fam]
        self.size = rng.choice([9.5, 10.0, 10.5])
        self.lead = round(self.size * rng.uniform(1.2, 1.32), 2)
        self.ncols = rng.choices([1, 2, 3], weights=[0.2, 0.55, 0.25])[0]
        self.gutter = rng.uniform(18, 28)
        self.mx = rng.uniform(50, 66)
        self.top = PAGE_H - rng.uniform(62, 74)
        self.bottom = rng.uniform(64, 78)
        self.fragment_rate = rng.choice([0.0, 0.0, 0.15, 0.3])
        self.cw = (PAGE_W - 2 * self.mx - self.gutter * (self.ncols - 1)) / self.ncols
        self.lines: list[Line] = []
        self.units: list[Unit] = []
        self.graphics: list[Graphic] = []
        self.page = 0
        self.col = 0
        self.col_top = self.top
        self.y = self.top
        self.full = False
        self.tables = 0

    # ------------------------------------------------------------ helpers
    def width(self, text: str, style: str, size: float) -> float:
        return stringWidth(text, self.fonts[style], size)

    def wrap(self, text: str, style: str, size: float, width: float, indent: float = 0.0) -> list[str]:
        words = text.split()
        out, cur = [], ""
        for w in words:
            cand = f"{cur} {w}".strip()
            limit = width - (indent if out else 0.0)
            if cur and self.width(cand, style, size) > limit:
                out.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            out.append(cur)
        return out

    def col_x(self, c: int) -> float:
        return self.mx + c * (self.cw + self.gutter)

    def advance(self) -> bool:
        if self.col + 1 < self.ncols:
            self.col += 1
            self.y = self.col_top
            return True
        if self.page + 1 >= self.max_pages:
            self.full = True
            return False
        self.page += 1
        self.col = 0
        self.col_top = self.top
        self.y = self.top
        return True

    def room(self, h: float) -> bool:
        return self.y - h >= self.bottom

    def ensure(self, h: float) -> bool:
        if self.room(h):
            return True
        if not self.advance():
            return False
        return self.room(h)

    def new_unit(self, role: str, block: int, **kw) -> Unit:
        u = Unit(len(self.units), role, block, **kw)
        self.units.append(u)
        return u

    def add_line(self, x: float, y: float, style: str, size: float, text: str, unit: int | None,
                 artifact: bool = False, gray: float = 0.0, fragment: bool = False) -> None:
        if fragment and not artifact and len(text.split()) >= 4 and self.r.random() < self.fragment_rate:
            words = text.split()
            cuts = sorted(self.r.sample(range(1, len(words)), min(len(words) - 1, self.r.randint(1, 2))))
            parts, last = [], 0
            for c in cuts + [len(words)]:
                parts.append(" ".join(words[last:c]))
                last = c
            cx = x
            for part in parts:
                self.lines.append(Line(len(self.lines), self.page, round(cx, 2), round(y, 2), style, size,
                                       part, unit, self.col, artifact, gray))
                cx += self.width(part + " ", style, size)
            return
        self.lines.append(Line(len(self.lines), self.page, round(x, 2), round(y, 2), style, size, text, unit,
                               self.col, artifact, gray))

    # ------------------------------------------------------------ blocks
    def title_block(self, blocks: list[Block]) -> int:
        """The H1 and the line under it run across the full width at the top of page one."""
        width = PAGE_W - 2 * self.mx
        hsize = self.r.choice([18.0, 20.0, 22.0])
        u = self.new_unit("H1", 0)
        y = self.top
        for ln in self.wrap(blocks[0].text, "bold", hsize, width):
            y -= hsize * 1.15
            self.add_line(self.mx, y, "bold", hsize, ln, u.id)
        used = 1
        if len(blocks) > 1 and blocks[1].kind == "p":
            u2 = self.new_unit("P", 1)
            y -= self.size * 0.8
            for ln in self.wrap(blocks[1].text, "italic", self.size, width):
                y -= self.lead
                self.add_line(self.mx, y, "italic", self.size, ln, u2.id)
            used = 2
        y -= self.size * 1.6
        self.graphics.append(Graphic(0, f"q 0.75 G 0.6 w {pdfio.fmt(self.mx)} {pdfio.fmt(y + self.size * 0.8)} m "
                                        f"{pdfio.fmt(PAGE_W - self.mx)} {pdfio.fmt(y + self.size * 0.8)} l S Q",
                                     "rule"))
        self.col_top = y
        self.y = y
        return used

    def heading(self, b: Block, bi: int) -> None:
        role = b.kind.upper()
        hsize = {"H2": self.size + self.r.choice([3.5, 4.0, 4.5]), "H3": self.size + self.r.choice([1.0, 1.5])}[role]
        lines = self.wrap(b.text, "bold", hsize, self.cw)
        need = len(lines) * hsize * 1.2 + hsize * 0.7 + 2 * self.lead
        if not self.ensure(need):
            return
        u = self.new_unit(role, bi)
        if self.y < self.col_top - 1:
            self.y -= hsize * 0.7
        for ln in lines:
            self.y -= hsize * 1.2
            self.add_line(self.col_x(self.col), self.y, "bold", hsize, ln, u.id)
        self.y -= hsize * 0.25

    def paragraph(self, b: Block, bi: int, style: str = "body") -> None:
        lines = self.wrap(b.text, style, self.size, self.cw)
        if not self.ensure(self.lead):
            return
        u = self.new_unit("P", bi)
        for ln in lines:
            if not self.ensure(self.lead):
                break
            self.y -= self.lead
            self.add_line(self.col_x(self.col), self.y, style, self.size, ln, u.id, fragment=True)
        self.y -= self.size * 0.6

    def listing(self, b: Block, bi: int) -> None:
        bullet = self.r.choice(["\u2022", "-", "\u2022"])
        ind = self.width(bullet + " ", "body", self.size) + 2
        for item in b.items:
            first = f"{bullet} {item}"
            lines = self.wrap(first, "body", self.size, self.cw, indent=ind)
            if not self.ensure(self.lead):
                return
            u = self.new_unit("LI", bi)
            for i, ln in enumerate(lines):
                if not self.ensure(self.lead):
                    break
                self.y -= self.lead
                x = self.col_x(self.col) + (ind if i else 0.0)
                self.add_line(x, self.y, "body", self.size, ln, u.id, fragment=True)
            self.y -= 2.0
        self.y -= self.size * 0.5

    def table(self, b: Block, bi: int) -> None:
        ncol = len(b.header)
        cell_w = self.cw / ncol
        tsize = self.size - 0.5
        rows = [b.header] + b.rows
        for row in rows:
            for c, txt in enumerate(row):
                style = "bold" if (row is b.header or (c == 0 and b.row_headers)) else "body"
                while self.width(txt, style, tsize) > cell_w - 6 and tsize > 6.0:
                    tsize -= 0.5
        row_h = round(tsize * 1.8, 2)
        h = row_h * len(rows) + 6
        if not self.ensure(h):
            return
        tid = self.tables
        self.tables += 1
        x0 = self.col_x(self.col)
        top = self.y - 3
        g = [f"q 0.55 G 0.5 w {pdfio.fmt(x0)} {pdfio.fmt(top - row_h * len(rows))} {pdfio.fmt(self.cw)} "
             f"{pdfio.fmt(row_h * len(rows))} re S"]
        for ri in range(1, len(rows)):
            yy = top - row_h * ri
            g.append(f"{pdfio.fmt(x0)} {pdfio.fmt(yy)} m {pdfio.fmt(x0 + self.cw)} {pdfio.fmt(yy)} l S")
        for ci in range(1, ncol):
            xx = x0 + cell_w * ci
            g.append(f"{pdfio.fmt(xx)} {pdfio.fmt(top)} m {pdfio.fmt(xx)} {pdfio.fmt(top - row_h * len(rows))} l S")
        g.append("Q")
        self.graphics.append(Graphic(self.page, " ".join(g), f"table{tid}"))
        for ri, row in enumerate(rows):
            base = top - row_h * ri - row_h * 0.68
            for ci, txt in enumerate(row):
                header = ri == 0
                rowhead = ci == 0 and b.row_headers and not header
                style = "bold" if header or rowhead else "body"
                if header:
                    role, scope = "TH", "Column"
                elif rowhead:
                    role, scope = "TH", "Row"
                else:
                    role, scope = "TD", None
                u = self.new_unit(role, bi, table=tid, row=ri, col=ci, scope=scope)
                tw = self.width(txt, style, tsize)
                numeric = txt.replace(".", "", 1).isdigit()
                cx = x0 + cell_w * ci + (cell_w - 3 - tw if numeric and ci > 0 else 3)
                self.add_line(cx, base, style, tsize, txt, u.id)
        self.y = top - row_h * len(rows) - self.size

    def figure(self, b: Block, bi: int) -> None:
        tsize = self.size - 0.5
        lsize = 7.5
        chart_h = 90.0
        h = tsize * 1.6 + chart_h + lsize * 3.2 + 8
        if not self.ensure(h):
            return
        x0 = self.col_x(self.col)
        u = self.new_unit("Figure", bi)
        top = self.y - 2
        title_lines = self.wrap(b.title, "bold", tsize, self.cw)
        y = top
        for ln in title_lines:
            y -= tsize * 1.25
            self.add_line(x0, y, "bold", tsize, ln, u.id)
        base = y - lsize * 1.6 - chart_h
        n = len(b.data)
        slot = self.cw / n
        bw = slot * 0.56
        vmax = max(v for _, v in b.data)
        g = [f"q 0.4 G 0.6 w {pdfio.fmt(x0)} {pdfio.fmt(base)} m {pdfio.fmt(x0 + self.cw)} {pdfio.fmt(base)} l S"]
        for i, (lab, v) in enumerate(b.data):
            bh = chart_h * v / vmax
            bx = x0 + slot * i + (slot - bw) / 2
            shade = 0.25 + 0.45 * (i / max(1, n - 1))
            g.append(f"{shade:.2f} g {pdfio.fmt(bx)} {pdfio.fmt(base)} {pdfio.fmt(bw)} {pdfio.fmt(bh)} re f")
            vs = f"{v:.1f}"
            ls = lsize
            while self.width(lab, "body", ls) > slot - 2 and ls > 5.0:
                ls -= 0.5
            self.add_line(bx + bw / 2 - self.width(vs, "body", lsize) / 2, base + bh + 2.5, "body", lsize, vs, u.id)
            self.add_line(x0 + slot * i + slot / 2 - self.width(lab, "body", ls) / 2, base - lsize * 1.3, "body", ls,
                          lab, u.id)
        g.append("Q")
        self.graphics.append(Graphic(self.page, " ".join(g), f"figure{u.id}"))
        top_lab, top_val = max(b.data, key=lambda d: d[1])
        u.facts = [b.title, top_lab, f"{top_val:.1f}"]
        self.y = base - lsize * 2.6 - 6

    def artifacts(self, short: str) -> None:
        npages = self.page + 1
        header = self.r.random() < 0.65
        style = self.r.choice(["page_of", "number", "dash"])
        for p in range(npages):
            if header:
                self.lines.append(Line(len(self.lines), p, round(self.mx, 2), round(PAGE_H - 40, 2), "italic", 8.0,
                                       short, None, -1, True, 0.35))
            label = {"page_of": f"Page {p + 1} of {npages}", "number": str(p + 1), "dash": f"- {p + 1} -"}[style]
            w = self.width(label, "body", 8.0)
            self.lines.append(Line(len(self.lines), p, round(PAGE_W / 2 - w / 2, 2), 36.0, "body", 8.0, label, None,
                                   -1, True, 0.35))

    def run(self) -> None:
        blocks = self.spec.blocks
        i = self.title_block(blocks)
        while i < len(blocks) and not self.full:
            b = blocks[i]
            if b.kind in ("h2", "h3"):
                self.heading(b, i)
            elif b.kind == "p":
                self.paragraph(b, i)
            elif b.kind == "list":
                self.listing(b, i)
            elif b.kind == "table":
                self.table(b, i)
            elif b.kind == "figure":
                self.figure(b, i)
            i += 1
        # drop units that got no lines (a block cut at the end of the last page)
        used = {ln.unit for ln in self.lines if ln.unit is not None}
        self.units = [u for u in self.units if u.id in used]
        self.artifacts(self.spec.short)


def _draw_order(r: random.Random, lay: _Layout, page: int, mode: str) -> list:
    """Return the page's drawing items (Line or Graphic) in content stream order for the trap mode."""
    lines = [ln for ln in lay.lines if ln.page == page]
    arts = [ln for ln in lines if ln.artifact]
    content = [ln for ln in lines if not ln.artifact]
    graphics = [g for g in lay.graphics if g.page == page]
    unit_of = {u.id: u for u in lay.units}
    if mode == "flow":
        items = content + graphics + arts
    elif mode == "rows":
        items = graphics + sorted(content, key=lambda ln: (-round(ln.y), ln.x)) + arts
    elif mode == "colrev":
        items = arts + sorted(content, key=lambda ln: (-ln.col, -ln.y, ln.x)) + graphics
    elif mode == "shuffle":
        groups: dict = {}
        for ln in content:
            groups.setdefault(ln.unit, []).append(ln)
        keys = list(groups)
        r.shuffle(keys)
        items = [ln for k in keys for ln in groups[k]]
        cut = r.randint(0, len(items))
        items = items[:cut] + graphics + items[cut:] + arts
    else:  # colmajor: tables by column, the rest in reading order, artifacts first
        def key(ln: Line):
            u = unit_of.get(ln.unit)
            if u is not None and u.table is not None:
                first = min(x.id for x in content if unit_of[x.unit].table == u.table)
                return (first, u.col, u.row)
            return (ln.id, 0, 0)
        items = arts + graphics + sorted(content, key=key)
    return items


def _stream(lay: _Layout, items: list) -> bytes:
    parts = []
    for it in items:
        if isinstance(it, Graphic):
            parts.append(it.ops)
        else:
            parts.append(
                f"BT {it.gray:.2f} g /{RES[it.style]} {pdfio.fmt(it.size)} Tf 1 0 0 1 {pdfio.fmt(it.x)} "
                f"{pdfio.fmt(it.y)} Tm " + pdfio.pdf_string(it.text).decode("latin-1") + " Tj ET")
    return ("\n".join(parts) + "\n").encode("latin-1")


def make_task(seed: int, max_pages: int = 2, mode: str | None = None) -> Task:
    """Build one task: the untagged PDF a miner gets and the truth the validator keeps."""
    r = random.Random(seed)
    spec = build_spec(r, max_table_cols=4)
    lay = _Layout(r, spec, max_pages)
    if lay.ncols == 3:
        spec = build_spec(random.Random(seed ^ 0x5F3759DF), max_table_cols=3)
        lay.spec = spec
    lay.run()
    npages = lay.page + 1
    modes = [mode or r.choices(MODES, weights=MODE_WEIGHTS)[0] for _ in range(npages)]
    orders = [_draw_order(r, lay, p, modes[p]) for p in range(npages)]
    streams = [_stream(lay, o) for o in orders]
    fonts = {RES[k]: v for k, v in lay.fonts.items()}
    pdf = pdfio.build_pdf(streams, fonts, title=spec.title)
    # map every drawn line to the text operator the walker sees
    opened = pdfio.open_pdf(pdf)
    pages_ops = pdfio.doc_text_ops(opened)
    line_rows = []
    for p, order in enumerate(orders):
        drawn = [it for it in order if isinstance(it, Line)]
        ops = pages_ops[p]
        if len(ops) != len(drawn):
            raise RuntimeError("generator and walker disagree on text operators")
        for op, ln in zip(ops, drawn, strict=True):
            line_rows.append([ln.id, p, op.seq, list(op.key), -1 if ln.unit is None else ln.unit, ln.artifact])
    line_rows.sort(key=lambda row: row[0])
    by_unit: dict[int, list[int]] = {}
    for ln in lay.lines:
        if ln.unit is not None:
            by_unit.setdefault(ln.unit, []).append(ln.id)
    units = []
    for u in lay.units:
        units.append({"id": u.id, "role": u.role, "block": u.block, "table": u.table, "row": u.row, "col": u.col,
                      "scope": u.scope, "facts": u.facts, "lines": by_unit.get(u.id, [])})
    truth = {
        "version": GENERATOR_VERSION,
        "seed": seed,
        "kind": spec.kind,
        "title": spec.title,
        "lang": "en-US",
        "pages": npages,
        "columns": lay.ncols,
        "modes": modes,
        "fragment_rate": lay.fragment_rate,
        "lines": line_rows,
        "units": units,
    }
    return Task(seed=seed, pdf=pdf, truth=truth)
