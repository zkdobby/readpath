# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""Score the free baseline and the reference miners on fresh tasks: the numbers the docs quote.

    python scripts/bench.py --tasks 200 --out docs/bench.json
"""
import argparse
import json
import random
import statistics
import time

from readpath import pdfio
from readpath.docgen import make_task
from readpath.reader import catalog_checks
from readpath.score import score
from readpath.taggers import baseline, layout
from tests.oracle import oracle_tag

STRATS = {
    "baseline (content order)": baseline.tag,
    "reference layout miner": lambda d: layout.tag(d, features=frozenset({"columns", "lists", "join"})),
    "reference plus miner": layout.tag,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261229)
    ap.add_argument("--out", default="docs/bench.json")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    seeds = [rng.getrandbits(48) for _ in range(args.tasks)]
    res = {k: [] for k in STRATS}
    res["oracle (answer key)"] = []
    parts = {k: {} for k in res}
    passes_checks = {k: 0 for k in res}
    t0 = time.time()
    for s in seeds:
        t = make_task(s, max_pages=rng.choice([1, 2, 2, 3]))
        outs = {k: fn(t.pdf) for k, fn in STRATS.items()}
        outs["oracle (answer key)"] = oracle_tag(t.pdf, t.truth)
        for k, out in outs.items():
            r = score(t.pdf, out, t.truth)
            res[k].append(r.score)
            for pk, pv in r.parts.items():
                parts[k].setdefault(pk, []).append(pv)
            if all(catalog_checks(pdfio.open_pdf(out)).values()):
                passes_checks[k] += 1
    summary = {
        "tasks": args.tasks, "seed": args.seed, "seconds": round(time.time() - t0, 1),
        "results": {k: {"mean": round(statistics.mean(v), 4), "median": round(statistics.median(v), 4),
                        "min": round(min(v), 4), "max": round(max(v), 4),
                        "passes_machine_checks": passes_checks[k],
                        "parts": {pk: round(statistics.mean(pv), 4) for pk, pv in parts[k].items()}}
                    for k, v in res.items()},
    }
    with open(args.out, "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary["results"], indent=1))


if __name__ == "__main__":
    main()
