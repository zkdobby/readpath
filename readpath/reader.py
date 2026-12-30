"""What a screen reader follows in a tagged PDF: the structure tree in order, down to marked content.

``read_structure`` walks the tree depth first, the order assistive technology reads it, and returns one
``Leaf`` per marked-content reference with the roles around it. It never trusts the file: it caps depth and
element count, resolves role maps with a hop limit and refuses cycles.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pikepdf

from . import limits

HEADINGS = {"H", "H1", "H2", "H3", "H4", "H5", "H6"}
BLOCK_ROLES = HEADINGS | {"P", "LI", "LBody", "Lbl", "TH", "TD", "Figure", "Caption", "Formula"}
STANDARD = BLOCK_ROLES | {
    "Document", "DocumentFragment", "Part", "Art", "Sect", "Div", "BlockQuote", "TOC", "TOCI", "Index",
    "NonStruct", "Private", "Table", "TR", "THead", "TBody", "TFoot", "L", "Span", "Quote", "Note",
    "Reference", "BibEntry", "Code", "Link", "Annot", "Ruby", "RB", "RT", "RP", "Warichu", "WT", "WP", "Form",
    "Aside", "Title", "FENote", "Sub", "Em", "Strong", "Artifact",
}
LANG_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8}){0,4}$")


class StructError(ValueError):
    pass


@dataclass
class Leaf:
    page: int
    mcid: int
    elem: int  # innermost block-level element
    role: str  # scoring role of that element (LBody and Lbl count as LI)
    tr: int | None
    table: int | None
    figure: int | None
    scope: str | None
    replaced: int | None  # element whose ActualText stands in for this content


@dataclass
class StructRead:
    leaves: list[Leaf] = field(default_factory=list)
    alt: dict[int, str] = field(default_factory=dict)  # figure element -> alt text
    actual: dict[int, str] = field(default_factory=dict)  # element -> ActualText
    elements: int = 0
    figures_without_alt: int = 0
    has_tree: bool = False
    roles_seen: dict[str, int] = field(default_factory=dict)


def _rolemap(root) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        rm = root.get("/RoleMap")
        if isinstance(rm, pikepdf.Dictionary):
            for k, v in list(rm.items())[:500]:
                if isinstance(v, pikepdf.Name):
                    out[str(k).lstrip("/")] = str(v).lstrip("/")
    except Exception:
        return {}
    return out


def resolve_role(s: str, rolemap: dict[str, str]) -> str:
    seen = 0
    while s not in STANDARD and s in rolemap and seen < limits.MAX_ROLEMAP_HOPS:
        s = rolemap[s]
        seen += 1
    return s


def _scope(elem) -> str | None:
    try:
        a = elem.get("/A")
        attrs = a if isinstance(a, pikepdf.Array) else [a]
        for item in attrs[:16]:
            if isinstance(item, pikepdf.Dictionary) and "/Scope" in item:
                return str(item.Scope).lstrip("/")
    except Exception:
        return None
    return None


def _text(obj, cap: int) -> str | None:
    try:
        if isinstance(obj, pikepdf.String):
            return str(obj)[:cap]
    except Exception:
        return None
    return None


def read_structure(pdf: pikepdf.Pdf) -> StructRead:
    out = StructRead()
    try:
        root = pdf.Root.get("/StructTreeRoot")
    except Exception:
        root = None
    if not isinstance(root, pikepdf.Dictionary):
        return out
    out.has_tree = True
    rolemap = _rolemap(root)
    pages = {}
    for i, p in enumerate(pdf.pages):
        try:
            pages[p.obj.objgen] = i
        except Exception:
            continue
    visited: set = set()
    counter = [0]
    # stack entries: (node, depth, ctx) where ctx = (page, elem, role, tr, table, figure, scope, replaced)
    ctx0 = (None, None, None, None, None, None, None, None)
    stack: list = [(root.get("/K"), 0, ctx0)]
    while stack:
        node, depth, ctx = stack.pop()
        if node is None:
            continue
        if depth > limits.MAX_STRUCT_DEPTH:
            raise StructError("structure tree too deep")
        if isinstance(node, pikepdf.Array):
            kids = list(node)
            if len(kids) > limits.MAX_STRUCT_ELEMS:
                raise StructError("too many kids")
            for kid in reversed(kids):
                stack.append((kid, depth + 1, ctx))
            continue
        page, elem, role, tr, table, figure, scope, replaced = ctx
        if isinstance(node, int) and not isinstance(node, bool):
            if page is not None and elem is not None:
                _emit(out, page, int(node), ctx)
            continue
        if not isinstance(node, pikepdf.Dictionary):
            continue
        if node.is_indirect:
            og = node.objgen
            if og in visited:
                continue
            visited.add(og)
        typ = str(node.get("/Type", "")) if "/Type" in node else ""
        if typ == "/MCR":
            pg = page
            if "/Pg" in node:
                try:
                    pg = pages.get(node.Pg.objgen, page)
                except Exception:
                    pg = page
            try:
                mcid = int(node.MCID)
            except Exception:
                continue
            if pg is not None and elem is not None:
                _emit(out, pg, mcid, (pg, elem, role, tr, table, figure, scope, replaced))
            continue
        if typ == "/OBJR" or "/S" not in node:
            continue
        counter[0] += 1
        if counter[0] > limits.MAX_STRUCT_ELEMS:
            raise StructError("too many structure elements")
        out.elements = counter[0]
        eid = counter[0]
        s = resolve_role(str(node.S).lstrip("/"), rolemap)
        out.roles_seen[s] = out.roles_seen.get(s, 0) + 1
        if "/Pg" in node:
            try:
                page = pages.get(node.Pg.objgen, page)
            except Exception:
                pass
        if s == "Artifact":
            continue
        if s in BLOCK_ROLES:
            # LBody and Lbl belong to their LI; keep the LI element as the unit
            if s in ("LBody", "Lbl") and role == "LI":
                pass
            else:
                elem, role = eid, ("LI" if s in ("LBody", "Lbl") else s)
                scope = _scope(node) if s == "TH" else None
        if s == "TR":
            tr = eid
        if s == "Table":
            table = eid
        if s == "Figure":
            figure = eid
            alt = _text(node.get("/Alt"), limits.MAX_ALT_CHARS) or _text(node.get("/ActualText"), limits.MAX_ALT_CHARS)
            if alt and alt.strip():
                out.alt[eid] = alt
            else:
                out.figures_without_alt += 1
        elif "/ActualText" in node and replaced is None:
            at = _text(node.get("/ActualText"), limits.MAX_ALT_CHARS)
            if at is not None:
                out.actual[eid] = at
                replaced = eid
        if elem is None:
            elem = eid
            role = role or "?"
        stack.append((node.get("/K"), depth + 1, (page, elem, role, tr, table, figure, scope, replaced)))
    return out


def _emit(out: StructRead, page: int, mcid: int, ctx) -> None:
    _, elem, role, tr, table, figure, scope, replaced = ctx
    out.leaves.append(Leaf(page, mcid, elem, role or "?", tr, table, figure, scope, replaced))


def catalog_checks(pdf: pikepdf.Pdf) -> dict[str, bool]:
    """The machine checks every accessibility checker runs first."""
    root = pdf.Root
    res = {"tagged": False, "marked": False, "language": False, "title": False}
    try:
        res["tagged"] = isinstance(root.get("/StructTreeRoot"), pikepdf.Dictionary)
        mi = root.get("/MarkInfo")
        res["marked"] = bool(isinstance(mi, pikepdf.Dictionary) and bool(mi.get("/Marked", False)))
        lang = root.get("/Lang")
        res["language"] = bool(isinstance(lang, pikepdf.String) and len(str(lang)) <= limits.MAX_LANG_CHARS
                               and LANG_RE.match(str(lang)))
        title = ""
        try:
            if "/Title" in pdf.docinfo:
                title = str(pdf.docinfo["/Title"]).strip()
        except Exception:
            title = ""
        vp = root.get("/ViewerPreferences")
        display = bool(isinstance(vp, pikepdf.Dictionary) and bool(vp.get("/DisplayDocTitle", False)))
        res["title"] = bool(title) and display
    except Exception:
        return res
    return res


def parent_tree_consistency(pdf: pikepdf.Pdf, read: StructRead) -> float:
    """Share of referenced marked content whose page ParentTree entry exists. 1.0 when nothing is referenced."""
    try:
        root = pdf.Root.get("/StructTreeRoot")
        pt = root.get("/ParentTree") if isinstance(root, pikepdf.Dictionary) else None
    except Exception:
        pt = None
    refs = {(lf.page, lf.mcid) for lf in read.leaves}
    if not refs:
        return 1.0
    if not isinstance(pt, pikepdf.Dictionary):
        return 0.0
    nums: dict[int, object] = {}
    stack = [(pt, 0)]
    seen = 0
    while stack:
        node, depth = stack.pop()
        seen += 1
        if depth > 16 or seen > 4096:
            break
        try:
            arr = node.get("/Nums")
            if isinstance(arr, pikepdf.Array):
                items = list(arr)[: 2 * limits.MAX_PAGES * 64]
                for i in range(0, len(items) - 1, 2):
                    try:
                        nums[int(items[i])] = items[i + 1]
                    except Exception:
                        continue
            kids = node.get("/Kids")
            if isinstance(kids, pikepdf.Array):
                for kid in list(kids)[:256]:
                    if isinstance(kid, pikepdf.Dictionary):
                        stack.append((kid, depth + 1))
        except Exception:
            continue
    ok = 0
    for page, mcid in refs:
        try:
            sp = int(pdf.pages[page].obj.get("/StructParents"))
            entry = nums.get(sp)
            if isinstance(entry, pikepdf.Array) and mcid < len(entry) and isinstance(entry[mcid], pikepdf.Dictionary):
                ok += 1
        except Exception:
            continue
    return ok / len(refs)
