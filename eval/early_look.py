"""A first check on the tuning area, before any more photos are downloaded."""

import sys
from pathlib import Path

import numpy as np

from eval.gate_a import p90_kept
from streetshift.dataset import join
from streetshift.early import EARLY_TRAIN, scoring_table, training_tables
from streetshift.net import NetJudge
from streetshift.rivals import RIVALS
from streetshift.train import train

RUNS = Path("runs/early")

if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]]
    tables, tune = training_tables(EARLY_TRAIN), scoring_table("Laguna Beach hills")
    if seeds:
        for seed in seeds:
            train(tables, tune, seed, RUNS / f"seed{seed}.pt")
        raise SystemExit
    columns = join(tables)
    judges = {name: make().fit(columns) for name, make in RIVALS.items()}
    judges |= {f"network seed {p.stem[4:]}": NetJudge(p) for p in sorted(RUNS.glob("seed*.pt"))}
    print(f"{'method':18s} " + "  ".join(f"keep {k:.0%}" for k in (0.4, 0.6, 0.8, 1.0)) + "   (90th-percentile miss, m)")
    for name, judge in judges.items():
        risk = judge.risk(tune)
        print(f"{name:18s} " + "  ".join(f"{p90_kept(tune.miss_m, risk, k):8.2f}" for k in (0.4, 0.6, 0.8, 1.0)))
