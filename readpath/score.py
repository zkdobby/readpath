"""Score a tagged PDF against the reading path the validator built into the task.

1. Gate: the miner's file must show exactly what the task showed. Same pages and boxes, the same multiset of
   text operators (position, font, size, bytes) and the same pixels at a coarse render. A file that fails
   the gate scores 0, so a miner cannot re-typeset the document into an easier one.
2. The reading path: walk the structure tree the way a screen reader does and map each marked-content
   reference back to the task's lines.
3. Parts: order (ordered pairs and adjacent pairs), roles, grouping (B-cubed F1 of lines into elements),
   tables (rows, tables, header scope), artifacts, figure alt text facts and PDF/UA basics.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

import pikepdf

from . import limits, pdfio
from .reader import HEADINGS, StructError, catalog_checks, parent_tree_consistency, read_structure

WEIGHTS = {"order": 0.35, "roles": 0.20, "grouping": 0.15, "tables": 0.10, "artifacts": 0.05, "alt": 0.05,
           "syntax": 0.10}


@dataclass
class Report:
    gate: bool
    reason: str
    score: float
    parts: dict[str, float] = field(default_factory=dict)
    checks: dict[str, bool] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"gate": self.gate, "reason": self.reason, "score": round(self.score, 4),
                "parts": {k: round(v, 4) for k, v in self.parts.items()}, "checks": self.checks}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "", s.lower())


# ---------------------------------------------------------------- gate

def _boxes(pdf: pikepdf.Pdf) -> list[tuple]:
    out = []
    for p in pdf.pages:
        try:
            out.append(tuple(round(float(v), 2) for v in p.mediabox))
        except Exception:
            out.append(())
    return out


def render_diff(a: bytes, b: bytes, pages: int) -> float:
    """Worst share of pixels that differ by more than 32 grey levels on any rendered page."""
    import numpy as np
    import pypdfium2 as pdfium

    da = pdfium.PdfDocument(a)
    db = pdfium.PdfDocument(b)
    worst = 0.0
    try:
        for i in range(min(pages, limits.RENDER_MAX_PAGES)):
            ia = np.asarray(da[i].render(scale=limits.RENDER_DPI / 72, grayscale=True).to_pil().convert("L"), dtype=np.int16)
            ib = np.asarray(db[i].render(scale=limits.RENDER_DPI / 72, grayscale=True).to_pil().convert("L"), dtype=np.int16)
            if ia.shape != ib.shape:
                return 1.0
            worst = max(worst, float((abs(ia - ib) > 32).mean()))
    finally:
        da.close()
        db.close()
    return worst


def gate(orig: bytes, out: bytes, render: bool = True) -> tuple[bool, str, pikepdf.Pdf | None, list]:
    try:
        po = pdfio.open_pdf(orig)
        pm = pdfio.open_pdf(out)
    except pdfio.PdfError as exc:
        return False, f"unreadable: {exc}", None, []
    if len(po.pages) != len(pm.pages):
        return False, "page count changed", None, []
    if _boxes(po) != _boxes(pm):
        return False, "page size changed", None, []
    try:
        ops_o = pdfio.doc_text_ops(po)
        ops_m = pdfio.doc_text_ops(pm)
    except pdfio.PdfError as exc:
        return False, f"unreadable content: {exc}", None, []
    sig_o = Counter(op.signature for row in ops_o for op in row)
    sig_m = Counter(op.signature for row in ops_m for op in row)
    if sig_o != sig_m:
        return False, "text changed", None, []
    if render:
        try:
            if render_diff(orig, out, len(po.pages)) > limits.RENDER_TOLERANCE:
                return False, "appearance changed", None, []
        except Exception:
            return False, "render failed", None, []
    return True, "ok", pm, ops_m


# ---------------------------------------------------------------- metrics

def _bit_concordant(positions: list[int]) -> int:
    """Pairs i<j with positions[i] < positions[j] (positions distinct)."""
    if not positions:
        return 0
    ranks = {p: i + 1 for i, p in enumerate(sorted(positions))}
    n = len(ranks)
    tree = [0] * (n + 1)
    good = 0
    for p in positions:
        r = ranks[p]
        i, s = r - 1, 0
        while i > 0:
            s += tree[i]
            i -= i & -i
        good += s
        i = r
        while i <= n:
            tree[i] += 1
            i += i & -i
    return good


def order_score(truth: list, heard: list) -> tuple[float, float, float]:
    """(order, pairs, adjacency). Missing truth items lose every pair they are in."""
    n = len(truth)
    if n < 2:
        return 1.0, 1.0, 1.0
    want = set(truth)
    first: dict = {}
    seq = []
    for it in heard:
        if it in want and it not in first:
            first[it] = len(seq)
            seq.append(it)
    pos = [first[t] for t in truth if t in first]
    pairs = _bit_concordant(pos) / (n * (n - 1) / 2)
    adj = sum(1 for a, b in zip(truth, truth[1:], strict=False) if a in first and b in first and first[b] == first[a] + 1)
    adjacency = adj / (n - 1)
    total = sum(1 for it in heard if it in want)
    dup = (len(first) / total) if total else 1.0
    return (0.5 * pairs + 0.5 * adjacency) * dup, pairs, adjacency


def bcubed(truth_cluster: dict, heard_cluster: dict, items: list) -> float:
    """B-cubed F1 over items; an item missing from heard_cluster scores 0."""
    if not items:
        return 1.0
    tc: dict = {}
    hc: dict = {}
    for it in items:
        tc.setdefault(truth_cluster[it], set()).add(it)
        if it in heard_cluster:
            hc.setdefault(heard_cluster[it], set()).add(it)
    total = 0.0
    for it in items:
        if it not in heard_cluster:
            continue
        a = tc[truth_cluster[it]]
        b = hc[heard_cluster[it]]
        inter = len(a & b)
        p, r = inter / len(b), inter / len(a)
        total += 2 * p * r / (p + r) if p + r else 0.0
    return total / len(items)


def _role_credit(want: str, got: str | None) -> float:
    if got is None:
        return 0.0
    if want == got:
        return 1.0
    if want in HEADINGS and got in HEADINGS:
        if got == "H" or want == "H":
            return 0.5
        return 0.5 if abs(int(want[1]) - int(got[1])) == 1 else 0.25
    return 0.0


def _facts_credit(facts: list[str], alt: str) -> float:
    if not facts:
        return 1.0
    a = norm(alt)
    title_words = [norm(w) for w in facts[0].split() if norm(w)]
    got = 0.0
    if title_words:
        got += sum(1 for w in title_words if w in a) / len(title_words) >= 0.6
    got += norm(facts[1]) in a
    got += norm(facts[2]) in a
    return got / 3


# ---------------------------------------------------------------- score

def score(orig: bytes, out: bytes, truth: dict, render: bool = True) -> Report:
    ok, reason, pm, ops_m = gate(orig, out, render=render)
    if not ok or pm is None:
        return Report(False, reason, 0.0)
    try:
        read = read_structure(pm)
    except StructError as exc:
        return Report(False, f"structure: {exc}", 0.0)

    line_of = {tuple(row[3]): row[0] for row in truth["lines"]}
    unit_of_line = {row[0]: row[4] for row in truth["lines"]}
    artifact_lines = {row[0] for row in truth["lines"] if row[5]}
    units = {u["id"]: u for u in truth["units"]}

    # content index of the returned file
    by_mc: dict[tuple[int, int], list[int]] = {}
    marked_artifact: set[int] = set()
    op_line: dict[tuple[int, int], int] = {}
    for row in ops_m:
        for op in row:
            lid = line_of.get(op.key)
            if lid is None:
                return Report(False, "unknown text operator", 0.0)
            op_line[(op.page, op.seq)] = lid
            if op.artifact:
                marked_artifact.add(lid)
            elif op.mcid is not None:
                by_mc.setdefault((op.page, op.mcid), []).append(lid)

    # ActualText that does not match the content replaces it: the reader never hears those lines
    texts: dict[int, str] = {}
    for row in ops_m:
        for op in row:
            texts[op_line[(op.page, op.seq)]] = op.decoded()
    replaced_ok: dict[int, bool] = {}
    for eid, at in read.actual.items():
        lines = [lid for lf in read.leaves if lf.replaced == eid for lid in by_mc.get((lf.page, lf.mcid), [])]
        replaced_ok[eid] = norm(at) == norm("".join(texts.get(lid, "") for lid in lines))

    # the heard sequence
    events: list[tuple[int, object]] = []  # (line id, leaf)
    for lf in read.leaves:
        if lf.replaced is not None and not replaced_ok.get(lf.replaced, False):
            continue
        for lid in by_mc.get((lf.page, lf.mcid), []):
            if lid in marked_artifact:
                continue
            events.append((lid, lf))

    # figure elements stand in for their lines when they carry alt text
    fig_unit: dict[int, int] = {}
    fig_votes: dict[int, Counter] = {}
    for lid, lf in events:
        if lf.figure is not None and lf.figure in read.alt:
            fig_votes.setdefault(lf.figure, Counter())[unit_of_line.get(lid, -1)] += 1
    for fe, votes in fig_votes.items():
        fig_unit[fe] = votes.most_common(1)[0][0]

    heard_items: list = []
    first_leaf: dict[int, object] = {}
    seen_fig: set[int] = set()
    for lid, lf in events:
        if lf.figure is not None and lf.figure in fig_unit:
            if lf.figure not in seen_fig:
                seen_fig.add(lf.figure)
                heard_items.append(("u", fig_unit[lf.figure]))
            continue
        heard_items.append(("l", lid))
        first_leaf.setdefault(lid, lf)

    truth_items: list = []
    content_lines: list[int] = []
    for u in truth["units"]:
        if u["role"] == "Figure":
            truth_items.append(("u", u["id"]))
        else:
            for lid in u["lines"]:
                truth_items.append(("l", lid))
                content_lines.append(lid)

    parts: dict[str, float] = {}
    parts["order"], pairs, adjacency = order_score(truth_items, heard_items)

    heard_fig_units = {it[1] for it in heard_items if it[0] == "u"}
    credits = []
    for kind, ident in truth_items:
        if kind == "u":
            credits.append(1.0 if ident in heard_fig_units else 0.0)
        else:
            lf = first_leaf.get(ident)
            credits.append(_role_credit(units[unit_of_line[ident]]["role"], lf.role if lf else None))
    parts["roles"] = sum(credits) / len(credits) if credits else 1.0

    truth_cluster = {lid: unit_of_line[lid] for lid in content_lines}
    heard_cluster = {lid: first_leaf[lid].elem for lid in content_lines if lid in first_leaf}
    parts["grouping"] = bcubed(truth_cluster, heard_cluster, content_lines)

    table_lines = [lid for lid in content_lines if units[unit_of_line[lid]]["table"] is not None]
    if table_lines:
        t_row = {lid: (units[unit_of_line[lid]]["table"], units[unit_of_line[lid]]["row"]) for lid in table_lines}
        h_row = {lid: ("tr", first_leaf[lid].tr) if first_leaf[lid].tr is not None else ("solo", lid)
                 for lid in table_lines if lid in first_leaf}
        t_tab = {lid: units[unit_of_line[lid]]["table"] for lid in table_lines}
        h_tab = {lid: ("t", first_leaf[lid].table) if first_leaf[lid].table is not None else ("solo", lid)
                 for lid in table_lines if lid in first_leaf}
        th = [lid for lid in table_lines if units[unit_of_line[lid]]["role"] == "TH"]
        scope_credit = []
        for lid in th:
            lf = first_leaf.get(lid)
            want = units[unit_of_line[lid]]["scope"]
            if lf is None or lf.role != "TH":
                scope_credit.append(0.0)
            elif lf.scope == want:
                scope_credit.append(1.0)
            elif lf.scope is None:
                scope_credit.append(0.5)
            else:
                scope_credit.append(0.0)
        parts["tables"] = (bcubed(t_row, h_row, table_lines) + bcubed(t_tab, h_tab, table_lines)
                           + (sum(scope_credit) / len(scope_credit) if scope_credit else 1.0)) / 3

    if artifact_lines:
        heard_lines = {lid for lid, _ in events}
        cred = []
        for lid in artifact_lines:
            if lid in heard_lines:
                cred.append(0.0)
            elif lid in marked_artifact:
                cred.append(1.0)
            else:
                cred.append(0.5)
        parts["artifacts"] = sum(cred) / len(cred)

    figures = [u for u in truth["units"] if u["role"] == "Figure"]
    if figures:
        cred = []
        for u in figures:
            fes = [fe for fe, uid in fig_unit.items() if uid == u["id"]]
            cred.append(max((_facts_credit(u["facts"], read.alt[fe]) for fe in fes), default=0.0))
        parts["alt"] = sum(cred) / len(cred)

    checks = catalog_checks(pm)
    content_total = len([lid for lid in line_of.values() if lid not in artifact_lines])
    heard_content = len({lid for lid, _ in events if lid not in artifact_lines})
    syntax = [float(checks["marked"]), float(checks["language"]), float(checks["title"]),
              parent_tree_consistency(pm, read),
              heard_content / content_total if content_total else 1.0,
              1.0 if read.figures_without_alt == 0 else 0.0]
    parts["syntax"] = sum(syntax) / len(syntax)

    wsum = sum(WEIGHTS[k] for k in parts)
    total = sum(WEIGHTS[k] * v for k, v in parts.items()) / wsum
    parts["pairs"] = pairs
    parts["adjacency"] = adjacency
    return Report(True, "ok", total, parts, checks)
