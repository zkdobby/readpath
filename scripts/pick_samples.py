"""Find showcase seeds: trap layouts where the free baseline reads badly and the reference miner reads well."""
from collections import Counter

from readpath.docgen import make_task
from readpath.score import score
from readpath.taggers import baseline, layout

found: dict[str, tuple] = {}
for seed in range(1, 4000):
    t = make_task(seed, max_pages=2)
    tr = t.truth
    roles = Counter(u["role"] for u in tr["units"])
    if tr["kind"] in found or tr["columns"] < 2 or tr["modes"][0] not in ("rows", "colrev"):
        continue
    if not (roles["TH"] and (roles["Figure"] or roles["LI"])):
        continue
    b = score(t.pdf, baseline.tag(t.pdf), tr, render=False).score
    p = score(t.pdf, layout.tag(t.pdf), tr, render=False).score
    if p >= 0.97 and b <= 0.62:
        found[tr["kind"]] = (seed, tr["title"], tr["pages"], tr["columns"], round(b, 3), round(p, 3))
        print(found[tr["kind"]], flush=True)
    if len(found) == 5:
        break
