"""The logical document: blocks in reading order, before any layout."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .corpus import BODIES, FUNDS, PLACES, Text, doc_title

KINDS = ("budget", "minutes", "notice", "course", "transit")


@dataclass
class Block:
    kind: str  # h1 h2 h3 p list table figure
    text: str = ""
    items: list[str] = field(default_factory=list)
    header: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    row_headers: bool = False
    title: str = ""
    data: list[tuple[str, float]] = field(default_factory=list)


@dataclass
class DocSpec:
    kind: str
    title: str
    short: str
    agency: str
    year: int
    blocks: list[Block]


def _table(t: Text, year: int, max_cols: int) -> Block:
    r = t.r
    ncols = r.randint(2, max(2, max_cols))
    nrows = r.randint(2, 5)
    funds = r.sample(FUNDS, nrows)
    years = [str(year - ncols + 1 + i) for i in range(ncols - 1)]
    header = ["Fund"] + years
    rows = []
    for f in funds:
        base = r.uniform(0.5, 30)
        vals = []
        for _ in years:
            base *= r.uniform(0.85, 1.2)
            vals.append(f"{base:.1f}")
        rows.append([f] + vals)
    return Block("table", header=header, rows=rows, row_headers=r.random() < 0.6)


def _figure(t: Text, year: int) -> Block:
    r = t.r
    n = r.randint(3, 5)
    labels = r.sample(FUNDS, n)
    data = [(lab.split()[0], round(r.uniform(1, 40), 1)) for lab in labels]
    # labels must be distinct after shortening
    seen, uniq = set(), []
    for lab, v in data:
        if lab not in seen:
            seen.add(lab)
            uniq.append((lab, v))
    return Block("figure", title=f"Spending by fund {year}, millions", data=uniq)


def build_spec(rng: random.Random, max_table_cols: int = 4) -> DocSpec:
    t = Text(rng)
    kind = rng.choice(KINDS)
    place = rng.choice(PLACES)
    body = rng.choice(BODIES)
    year = rng.randint(2025, 2028)
    title = doc_title(t, kind, place, body, year)
    blocks: list[Block] = [Block("h1", text=title)]
    blocks.append(Block("p", text=f"Prepared by {t.person()} for the {place} {body}, {t.date(year)}."))
    nsec = rng.randint(2, 4)
    used_table = used_fig = False
    for s in range(nsec):
        topic = rng.choice(FUNDS)
        blocks.append(Block("h2", text=f"{s + 1}. {topic}"))
        for _ in range(rng.randint(1, 2)):
            blocks.append(Block("p", text=t.paragraph(topic, year)))
        roll = rng.random()
        if roll < 0.35:
            blocks.append(Block("list", items=[t.item(topic, year) for _ in range(rng.randint(2, 5))]))
        elif roll < 0.6 and not used_table:
            blocks.append(Block("p", text=f"Table {s + 1} lists {topic.lower()} and related funds in millions of dollars."))
            blocks.append(_table(t, year, max_table_cols))
            used_table = True
        elif roll < 0.8 and not used_fig:
            blocks.append(_figure(t, year))
            used_fig = True
        if rng.random() < 0.45:
            blocks.append(Block("h3", text=rng.choice(["Next steps", "Public comment", "Background", "Funding",
                                                        "Schedule", "Contacts"])))
            blocks.append(Block("p", text=t.paragraph(topic, year, rng.randint(2, 3))))
    if not used_table and rng.random() < 0.7:
        blocks.append(Block("h2", text=f"{nsec + 1}. Totals"))
        blocks.append(_table(t, year, max_table_cols))
    return DocSpec(kind=kind, title=title, short=f"{place} {body}", agency=f"{place} {body}", year=year,
                   blocks=blocks)
