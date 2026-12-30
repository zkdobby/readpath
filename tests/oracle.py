"""A tagger that knows the answer: builds the plan from the task truth. Used to prove the scorer's ceiling."""
from readpath.taggers.common import Node, write_tagged


def oracle_plan(truth: dict) -> tuple[Node, set]:
    ref = {row[0]: (row[1], row[2]) for row in truth["lines"]}
    doc = Node("Document")
    cur_list = None
    tables: dict = {}
    for u in truth["units"]:
        ops = [ref[line] for line in u["lines"]]
        role = u["role"]
        if role == "LI":
            if cur_list is None:
                cur_list = Node("L")
                doc.kids.append(cur_list)
            cur_list.kids.append(Node("LI", kids=[Node("LBody", ops=ops)]))
            continue
        cur_list = None
        if role in ("TH", "TD"):
            t = tables.get(u["table"])
            if t is None:
                t = (Node("Table"), {})
                tables[u["table"]] = t
                doc.kids.append(t[0])
            row = t[1].get(u["row"])
            if row is None:
                row = Node("TR")
                t[1][u["row"]] = row
                t[0].kids.append(row)
            row.kids.append(Node(role, ops=ops, scope=u["scope"]))
            continue
        if role == "Figure":
            f = u["facts"]
            doc.kids.append(Node("Figure", ops=ops, alt=f"Bar chart. {f[0]}. Highest is {f[1]} at {f[2]}."))
            continue
        doc.kids.append(Node(role, ops=ops))
    arts = {ref[row[0]] for row in truth["lines"] if row[5]}
    return doc, arts


def oracle_tag(pdf: bytes, truth: dict) -> bytes:
    doc, arts = oracle_plan(truth)
    return write_tagged(pdf, doc, arts, lang="en-US")
