"""Turn a PDF into what a screen reader says, utterance by utterance.

A tagged file is read along its structure tree. An untagged file is read in content stream order, the order
assistive technology falls back to when a PDF has no tags. Each utterance carries a role, the words and the
text operators it came from, so an interface can highlight them on the page.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import pdfio
from .reader import read_structure

SPOKEN = {"H1": "Heading level 1", "H2": "Heading level 2", "H3": "Heading level 3", "H4": "Heading level 4",
          "H5": "Heading level 5", "H6": "Heading level 6", "H": "Heading", "LI": "Bullet", "TH": "Header",
          "TD": "Cell", "Figure": "Graphic", "Caption": "Caption"}


@dataclass
class Utterance:
    role: str
    text: str
    page: int
    refs: list[tuple[int, int]] = field(default_factory=list)  # (page, seq) text operators
    scope: str | None = None

    def spoken(self) -> str:
        lead = SPOKEN.get(self.role)
        if self.role == "TH" and self.scope:
            lead = f"{self.scope} header"
        return f"{lead}: {self.text}" if lead else self.text

    def as_dict(self) -> dict:
        return {"role": self.role, "text": self.text, "spoken": self.spoken(), "page": self.page,
                "refs": [list(r) for r in self.refs], "scope": self.scope}


def _join(parts: list[str]) -> str:
    out = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        out = f"{out} {p}" if out else p
    return out


def read_aloud(data: bytes, max_utterances: int = 2000) -> dict:
    pdf = pdfio.open_pdf(data)
    ops = pdfio.doc_text_ops(pdf)
    read = read_structure(pdf)
    utt: list[Utterance] = []
    if not read.has_tree or not read.leaves:
        for row in ops:
            for op in row:
                if len(utt) >= max_utterances:
                    break
                utt.append(Utterance("Text", op.decoded().strip(), op.page, [(op.page, op.seq)]))
        utt = [u for u in utt if u.text]
        return {"tagged": False, "utterances": [u.as_dict() for u in utt], "heard_ops": sum(len(u.refs) for u in utt),
                "total_ops": sum(len(r) for r in ops)}
    by_mc: dict[tuple[int, int], list[pdfio.TextOp]] = {}
    for row in ops:
        for op in row:
            if op.mcid is not None and not op.artifact:
                by_mc.setdefault((op.page, op.mcid), []).append(op)
    cur_elem = None
    seen_fig: set[int] = set()
    for lf in read.leaves:
        if len(utt) >= max_utterances:
            break
        got = by_mc.get((lf.page, lf.mcid), [])
        if lf.figure is not None and lf.figure in read.alt:
            if lf.figure not in seen_fig:
                seen_fig.add(lf.figure)
                utt.append(Utterance("Figure", read.alt[lf.figure], lf.page, [(o.page, o.seq) for o in got]))
            elif utt and utt[-1].role == "Figure":
                utt[-1].refs.extend((o.page, o.seq) for o in got)
            continue
        if lf.replaced is not None and lf.replaced in read.actual:
            if cur_elem != ("r", lf.replaced):
                utt.append(Utterance(lf.role, read.actual[lf.replaced], lf.page, []))
                cur_elem = ("r", lf.replaced)
            utt[-1].refs.extend((o.page, o.seq) for o in got)
            continue
        text = _join([o.decoded() for o in got])
        if cur_elem == lf.elem and utt:
            utt[-1].text = _join([utt[-1].text, text])
            utt[-1].refs.extend((o.page, o.seq) for o in got)
        else:
            utt.append(Utterance(lf.role if lf.role != "?" else "Text", text, lf.page,
                                 [(o.page, o.seq) for o in got], lf.scope))
            cur_elem = lf.elem
    utt = [u for u in utt if u.text]
    return {"tagged": True, "utterances": [u.as_dict() for u in utt], "heard_ops": sum(len(u.refs) for u in utt),
            "total_ops": sum(len(r) for r in ops)}


def plain(transcript: dict) -> str:
    return "\n".join(u["spoken"] for u in transcript["utterances"])
