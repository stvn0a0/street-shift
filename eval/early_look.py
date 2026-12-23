"""A first check on the tuning area, before any more photos are downloaded."""

import sys
from pathlib import Path

from eval.gate_a import gate, p90_kept
from streetshift.dataset import join
from streetshift.early import EARLY_TRAIN, scoring_table, training_tables
from streetshift.net import NetJudge
from streetshift.rivals import RIVALS, Trees
from streetshift.train import train

RUNS = Path("runs/early")

if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]]
    tables, tune = training_tables(EARLY_TRAIN), scoring_table("Laguna Beach hills")
    if seeds:
        for seed in seeds:
            train(tables, tune, seed, RUNS / f"seed{seed}.pt", epochs=8)
        raise SystemExit
    columns = join(tables)
    rules = {name: make().fit(columns) for name, make in RIVALS.items()}
    trees = Trees().fit(columns)
    networks = {f"network {p.stem[4:]}": NetJudge(p) for p in sorted(RUNS.glob("seed*.pt"))}
    for title, t in (("still hills", tune), ("made-up sliding ground", scoring_table("Laguna Beach hills", sliding=True))):
        print(f"\n{title}: 90th-percentile miss in meters among the most trusted share")
        risks = {n: j.risk(t) for n, j in rules.items()}
        others = {"trees": trees.risk(t)} | {n: j.risk(t) for n, j in networks.items()}
        for name, risk in ({**risks, **others, "perfect": t.miss_m}).items():
            print(f"  {name:12s}" + "".join(f"{p90_kept(t.miss_m, risk, k):8.2f} ({k:.0%})" for k in (0.4, 0.6, 0.8)))
        for name, risk in others.items():
            r = gate(t.miss_m, t.block, risks, risk, n_boot=300)
            print(f"  {name}: {r.gain:.1%} better than {r.rival}, 95% interval {r.low:.1%} to {r.high:.1%}")
