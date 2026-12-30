"""Shared tagging machinery for miners: geometry of every text operator and a writer for tagged PDFs.

``write_tagged`` never changes what a page shows. It removes old marked content, wraps each text-showing
operator that the plan names in ``/Role <</MCID n>> BDC ... EMC`` (inside the text object, which the PDF
specification allows), marks named artifacts and graphics runs as ``/Artifact``, then writes the structure
tree, the ParentTree, ``/MarkInfo``, ``/Lang``, the title and ``DisplayDocTitle``.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import pikepdf
from reportlab.pdfbase.pdfmetrics import stringWidth

from .. import pdfio

STD14 = {"Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique", "Times-Roman", "Times-Bold",
         "Times-Italic", "Times-BoldItalic", "Courier", "Courier-Bold", "Courier-Oblique", "Courier-BoldOblique"}
MC_OPS = {"BMC", "BDC", "EMC", "MP", "DP"}
PAINT_OPS = {"S", "s", "f", "F", "f*", "B", "B*", "b", "b*", "Do", "sh"}


@dataclass
class Glyphs:
    """A text operator with its box in user space."""
    op: pdfio.TextOp
    text: str
    x0: float
    x1: float
    y: float
    size: float
    bold: bool
    italic: bool

    @property
    def top(self) -> float:
        return self.y + 0.78 * self.size

    @property
    def bottom(self) -> float:
        return self.y - 0.24 * self.size

    @property
    def ref(self) -> tuple[int, int]:
        return (self.op.page, self.op.seq)


@dataclass
class Node:
    role: str
    kids: list[Node] = field(default_factory=list)
    ops: list[tuple[int, int]] = field(default_factory=list)
    alt: str | None = None
    scope: str | None = None


def text_width(text: str, font: str, size: float) -> float:
    base = font.split("+")[-1]
    if base in STD14:
        try:
            return stringWidth(text, base, size)
        except Exception:
            pass
    return 0.5 * size * len(text)


def geometry(pdf: pikepdf.Pdf) -> list[list[Glyphs]]:
    pages = []
    for ops in pdfio.doc_text_ops(pdf):
        row = []
        for op in ops:
            t = op.decoded()
            w = text_width(t, op.font, op.size)
            f = op.font.lower()
            row.append(Glyphs(op, t, op.x, op.x + w, op.y, op.size, "bold" in f, "italic" in f or "oblique" in f))
        pages.append(row)
    return pages


@dataclass
class Path:
    kind: str  # "rect" or "line"
    fill: bool
    x0: float
    y0: float
    x1: float
    y1: float


def paths(pdf: pikepdf.Pdf, pno: int) -> list[Path]:
    """Rectangles and straight segments painted on a page, in user space (enough to find rules and bars)."""
    out: list[Path] = []
    ctm = pdfio.IDENTITY
    stack: list = []
    pending: list[tuple] = []
    cur = None
    for ins in pdfio.instructions(pdf.pages[pno]):
        if isinstance(ins, pikepdf.ContentStreamInlineImage):
            continue
        op = str(ins.operator)
        a = ins.operands
        try:
            if op == "q":
                stack.append(ctm)
            elif op == "Q":
                ctm = stack.pop() if stack else pdfio.IDENTITY
            elif op == "cm" and len(a) == 6:
                ctm = pdfio.mul(tuple(float(v) for v in a), ctm)
            elif op == "re" and len(a) == 4:
                x, y, w, h = (float(v) for v in a)
                p0 = _apply(ctm, x, y)
                p1 = _apply(ctm, x + w, y + h)
                pending.append(("rect", min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])))
            elif op == "m" and len(a) == 2:
                cur = _apply(ctm, float(a[0]), float(a[1]))
            elif op == "l" and len(a) == 2 and cur is not None:
                nxt = _apply(ctm, float(a[0]), float(a[1]))
                pending.append(("line", cur[0], cur[1], nxt[0], nxt[1]))
                cur = nxt
            elif op in PAINT_OPS or op == "n":
                fill = op in {"f", "F", "f*", "B", "B*", "b", "b*"}
                if op != "n":
                    for kind, x0, y0, x1, y1 in pending:
                        out.append(Path(kind, fill, x0, y0, x1, y1))
                pending = []
                cur = None
        except (ValueError, TypeError):
            continue
    return out


def _apply(m: tuple, x: float, y: float) -> tuple[float, float]:
    return (x * m[0] + y * m[2] + m[4], x * m[1] + y * m[3] + m[5])


def write_tagged(data: bytes, root: Node, artifacts: set[tuple[int, int]], lang: str = "en-US",
                 title: str | None = None) -> bytes:
    pdf = pdfio.open_pdf(data)
    # every op the plan names, in plan order, with its node
    owner: dict[tuple[int, int], Node] = {}

    def visit(n: Node) -> None:
        for ref in n.ops:
            owner.setdefault(ref, n)
        for k in n.kids:
            visit(k)

    visit(root)
    mcid_of: dict[tuple[int, int], int] = {}
    parent_rows: list[dict[int, Node]] = []
    for pno, page in enumerate(pdf.pages):
        ins_list = pdfio.instructions(page)
        new_ops: list = []
        seq = 0
        next_mcid = 0
        row: dict[int, Node] = {}
        depth_q = 0
        segment: list = []

        def flush_segment(new_ops: list = new_ops) -> None:
            # wrap a balanced graphics run between text objects as an artifact
            nonlocal segment
            if not segment:
                return
            depth, ok, painted = 0, True, False
            for s in segment:
                o = str(s.operator) if not isinstance(s, pikepdf.ContentStreamInlineImage) else "INLINE"
                if o == "q":
                    depth += 1
                elif o == "Q":
                    depth -= 1
                    if depth < 0:
                        ok = False
                if o in PAINT_OPS or o == "INLINE":
                    painted = True
            if ok and depth == 0 and painted:
                new_ops.append(pikepdf.ContentStreamInstruction([pikepdf.Name("/Artifact")], pikepdf.Operator("BMC")))
                new_ops.extend(segment)
                new_ops.append(pikepdf.ContentStreamInstruction([], pikepdf.Operator("EMC")))
            else:
                new_ops.extend(segment)
            segment = []

        in_text = False
        for ins in ins_list:
            if isinstance(ins, pikepdf.ContentStreamInlineImage):
                (segment if not in_text else new_ops).append(ins)
                continue
            op = str(ins.operator)
            if op in MC_OPS:
                continue  # old marked content goes; the new tags replace it
            if op == "BT":
                flush_segment()
                in_text = True
                new_ops.append(ins)
                continue
            if op == "ET":
                in_text = False
                new_ops.append(ins)
                continue
            if op in pdfio.SHOW_OPS and not in_text:
                seq += 1  # malformed: text shown outside a text object; keep the walker's count
                segment.append(ins)
                continue
            if not in_text:
                if op == "q":
                    depth_q += 1
                elif op == "Q":
                    depth_q -= 1
                segment.append(ins)
                continue
            if op in pdfio.SHOW_OPS:
                ref = (pno, seq)
                seq += 1
                node = owner.get(ref)
                if node is not None:
                    m = next_mcid
                    next_mcid += 1
                    mcid_of[ref] = m
                    row[m] = node
                    tag = pikepdf.Name("/" + (node.role if node.role.isalnum() else "Span"))
                    new_ops.append(pikepdf.ContentStreamInstruction([tag, pikepdf.Dictionary(MCID=m)],
                                                                    pikepdf.Operator("BDC")))
                    new_ops.append(ins)
                    new_ops.append(pikepdf.ContentStreamInstruction([], pikepdf.Operator("EMC")))
                elif ref in artifacts:
                    new_ops.append(pikepdf.ContentStreamInstruction(
                        [pikepdf.Name("/Artifact"), pikepdf.Dictionary(Type=pikepdf.Name.Pagination)],
                        pikepdf.Operator("BDC")))
                    new_ops.append(ins)
                    new_ops.append(pikepdf.ContentStreamInstruction([], pikepdf.Operator("EMC")))
                else:
                    new_ops.append(ins)
                continue
            new_ops.append(ins)
        flush_segment()
        page.obj.Contents = pdf.make_stream(pikepdf.unparse_content_stream(new_ops))
        parent_rows.append(row)

    # structure elements
    page_objs = [p.obj for p in pdf.pages]
    elem_of: dict[int, pikepdf.Object] = {}

    def build(n: Node, parent) -> pikepdf.Object:
        e = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.StructElem, S=pikepdf.Name("/" + n.role),
                                                 P=parent))
        elem_of[id(n)] = e
        kids = pikepdf.Array()
        first_page = None
        for ref in n.ops:
            if ref not in mcid_of or owner.get(ref) is not n:
                continue
            pno = ref[0]
            if first_page is None:
                first_page = pno
                e.Pg = page_objs[pno]
            if pno == first_page:
                kids.append(mcid_of[ref])
            else:
                kids.append(pikepdf.Dictionary(Type=pikepdf.Name.MCR, Pg=page_objs[pno], MCID=mcid_of[ref]))
        for k in n.kids:
            kids.append(build(k, e))
        e.K = kids
        if n.alt is not None:
            e.Alt = pikepdf.String(n.alt[:1500])
        if n.scope is not None:
            e.A = pikepdf.Dictionary(O=pikepdf.Name.Table, Scope=pikepdf.Name("/" + n.scope))
        return e

    tree = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.StructTreeRoot))
    doc_elem = build(root, tree)
    nums = pikepdf.Array()
    for pno, row in enumerate(parent_rows):
        arr = pikepdf.Array()
        for m in range(len(row)):
            arr.append(elem_of[id(row[m])])
        nums.append(pno)
        nums.append(pdf.make_indirect(arr))
        page_objs[pno].StructParents = pno
        page_objs[pno].Tabs = pikepdf.Name.S
    tree.K = pikepdf.Array([doc_elem])
    tree.ParentTree = pdf.make_indirect(pikepdf.Dictionary(Nums=nums))
    tree.ParentTreeNextKey = len(parent_rows)
    pdf.Root.StructTreeRoot = tree
    pdf.Root.MarkInfo = pikepdf.Dictionary(Marked=True)
    pdf.Root.Lang = pikepdf.String(lang)
    pdf.Root.ViewerPreferences = pikepdf.Dictionary(DisplayDocTitle=True)
    if title is None:
        try:
            title = str(pdf.docinfo.get("/Title", "")) or None
        except Exception:
            title = None
    if title:
        pdf.docinfo["/Title"] = title
        try:
            with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
                meta["dc:title"] = title
        except Exception:
            pass
    buf = io.BytesIO()
    pdf.save(buf, deterministic_id=True, compress_streams=True)
    return buf.getvalue()
