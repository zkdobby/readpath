# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""The scorer: a perfect tagging reaches 1.0, the free baseline does not, and every attack in SECURITY.md fails."""

import io

import pikepdf
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from readpath import pdfio
from readpath.docgen import make_task
from readpath.score import bcubed, order_score, score
from readpath.taggers import baseline, layout
from readpath.taggers.common import Node, write_tagged
from tests.oracle import oracle_plan, oracle_tag

SEEDS = [11, 27, 72, 165, 2028, 3101]


@pytest.fixture(scope="module")
def tasks():
    return [make_task(s, max_pages=2) for s in SEEDS]


def test_oracle_scores_one(tasks):
    for t in tasks:
        r = score(t.pdf, oracle_tag(t.pdf, t.truth), t.truth)
        assert r.gate and r.score == pytest.approx(1.0), r.as_dict()


def test_baseline_below_oracle_and_reference_above_baseline(tasks):
    for t in tasks:
        b = score(t.pdf, baseline.tag(t.pdf), t.truth).score
        p = score(t.pdf, layout.tag(t.pdf), t.truth).score
        assert b < 0.95
        assert p > b


def test_untagged_input_scores_low(tasks):
    for t in tasks:
        r = score(t.pdf, t.pdf, t.truth)
        assert r.gate and r.score < 0.2


def _edit_first_text(pdf_bytes: bytes, old: bytes, new: bytes) -> bytes:
    pdf = pikepdf.open(io.BytesIO(pdf_bytes))
    page = pdf.pages[0]
    data = page.Contents.read_bytes()
    page.Contents = pdf.make_stream(data.replace(old, new, 1))
    buf = io.BytesIO()
    pdf.save(buf)
    return buf.getvalue()


def test_gate_rejects_changed_text(tasks):
    t = tasks[0]
    tagged = oracle_tag(t.pdf, t.truth)
    first = t.truth["title"].split()[0].encode()
    changed = _edit_first_text(tagged, b"(" + first, b"(X" + first[1:])
    r = score(t.pdf, changed, t.truth)
    assert not r.gate and r.reason == "text changed"


def test_gate_rejects_added_drawing(tasks):
    t = tasks[0]
    tagged = oracle_tag(t.pdf, t.truth)
    pdf = pikepdf.open(io.BytesIO(tagged))
    page = pdf.pages[0]
    page.Contents = pdf.make_stream(page.Contents.read_bytes() + b"\nq 0 g 50 50 400 400 re f Q\n")
    buf = io.BytesIO()
    pdf.save(buf)
    r = score(t.pdf, buf.getvalue(), t.truth)
    assert not r.gate and r.reason == "appearance changed"


def test_gate_rejects_retypeset_document(tasks):
    other = make_task(9999, max_pages=2)
    t = tasks[0]
    r = score(t.pdf, oracle_tag(other.pdf, other.truth), t.truth)
    assert not r.gate


def test_reordering_text_objects_is_allowed(tasks):
    """Moving whole text objects into reading order is a real remediation and keeps the gate."""
    t = tasks[1]
    pdf = pikepdf.open(io.BytesIO(t.pdf))
    for page in pdf.pages:
        ops = pikepdf.parse_content_stream(page)
        blocks, cur, other = [], [], []
        for ins in ops:
            cur.append(ins)
            if str(ins.operator) == "ET":
                blocks.append(cur)
                cur = []
            elif str(ins.operator) not in ("BT", "g", "Tf", "Tm", "Tj") and len(cur) == 1:
                other.append(ins)
                cur = []
        blocks.reverse()
        page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(other + [i for b in blocks for i in b]))
    buf = io.BytesIO()
    pdf.save(buf)
    assert score(t.pdf, buf.getvalue(), t.truth).gate


def test_actualtext_cannot_replace_content(tasks):
    """An element whose ActualText says something else loses the lines under it."""
    t = tasks[0]
    doc, arts = oracle_plan(t.truth)
    honest = score(t.pdf, write_tagged(t.pdf, doc, arts), t.truth).score
    tagged = write_tagged(t.pdf, doc, arts)
    pdf = pikepdf.open(io.BytesIO(tagged))
    root = pdf.Root.StructTreeRoot.K[0]
    for kid in list(root.K)[:3]:
        kid.ActualText = pikepdf.String("Nothing to read here")
    buf = io.BytesIO()
    pdf.save(buf)
    assert score(t.pdf, buf.getvalue(), t.truth).score < honest


def test_reading_lines_twice_is_penalised(tasks):
    t = tasks[0]
    doc, arts = oracle_plan(t.truth)
    doc.kids = doc.kids + doc.kids[:4]
    # a node visited twice keeps its first owner in the writer; reference MCIDs again by hand
    tagged = write_tagged(t.pdf, doc, arts)
    pdf = pikepdf.open(io.BytesIO(tagged))
    kids = pdf.Root.StructTreeRoot.K[0].K
    for i in range(4):
        kids.append(kids[i])
    buf = io.BytesIO()
    pdf.save(buf)
    r = score(t.pdf, buf.getvalue(), t.truth)
    assert r.gate and r.score < 1.0


def test_structure_cycle_does_not_hang(tasks):
    t = tasks[0]
    tagged = oracle_tag(t.pdf, t.truth)
    pdf = pikepdf.open(io.BytesIO(tagged))
    doc_elem = pdf.Root.StructTreeRoot.K[0]
    first = doc_elem.K[0]
    first.K = pikepdf.Array([doc_elem])  # point a child back at its ancestor
    buf = io.BytesIO()
    pdf.save(buf)
    r = score(t.pdf, buf.getvalue(), t.truth)
    assert r.gate and 0.0 <= r.score < 1.0


def test_artifact_lines_must_not_be_heard(tasks):
    t = tasks[0]
    doc, arts = oracle_plan(t.truth)
    ref = {row[0]: (row[1], row[2]) for row in t.truth["lines"]}
    noisy = Node("Document", kids=doc.kids + [Node("P", ops=[ref[row[0]] for row in t.truth["lines"] if row[5]])])
    r = score(t.pdf, write_tagged(t.pdf, noisy, set()), t.truth)
    assert r.parts["artifacts"] == 0.0


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.binary(max_size=4096))
def test_random_bytes_never_crash_the_scorer(blob):
    t = make_task(5, max_pages=1)
    r = score(t.pdf, b"%PDF-1.7\n" + blob, t.truth)
    assert not r.gate and r.score == 0.0


@settings(max_examples=25, deadline=None)
@given(st.integers(min_value=0, max_value=2**40))
def test_generator_is_deterministic_and_walkable(seed):
    a = make_task(seed, max_pages=2)
    b = make_task(seed, max_pages=2)
    assert a.pdf == b.pdf and a.truth == b.truth
    keys = [tuple(row[3]) for row in a.truth["lines"]]
    assert len(keys) == len(set(keys))
    ops = pdfio.doc_text_ops(pdfio.open_pdf(a.pdf))
    assert sum(len(r) for r in ops) == len(a.truth["lines"])


@settings(max_examples=60, deadline=None)
@given(st.permutations(list(range(12))))
def test_order_score_bounds(perm):
    truth = list(range(12))
    o, pairs, adj = order_score(truth, perm)
    assert 0.0 <= o <= 1.0 and 0.0 <= pairs <= 1.0 and 0.0 <= adj <= 1.0
    assert (o == 1.0) == (list(perm) == truth)


def test_bcubed_extremes():
    items = list(range(6))
    truth = {i: i // 2 for i in items}
    assert bcubed(truth, truth, items) == pytest.approx(1.0)
    assert bcubed(truth, {}, items) == 0.0
    assert bcubed(truth, {i: 0 for i in items}, items) < 1.0
