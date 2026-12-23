"""The one retry of gate A. Train: python -m eval.retry 0 1 2. Score, once: python -m eval.retry"""

import sys
from pathlib import Path

import torch

from eval.run_gate_a import report
from streetshift.areas import AREAS
from streetshift.dataset import join
from streetshift.early import scoring_table, training_tables
from streetshift.net import NetJudge, log_scales, t_loss
from streetshift.rivals import RIVALS, Trees
from streetshift.train import train

RETRY_TRAIN = tuple(a.name for a in AREAS if a.split in ("train", "test"))
SPARE = tuple(a.name for a in AREAS if a.split == "spare")
RUNS = Path("runs/retry")


def judged(losses: dict[str, float]) -> str:
    return min(losses, key=losses.get)


def main(names: tuple[str, ...]) -> None:
    columns, tune = join(training_tables(RETRY_TRAIN)), scoring_table("Laguna Beach hills")
    rules = {name: make().fit(columns) for name, make in RIVALS.items()}
    networks = {f"network {p.stem[4:]}": NetJudge(p) for p in sorted(RUNS.glob("seed*.pt"))}
    losses = {}
    for name, judge in networks.items():
        scales = log_scales(judge.net, tune)
        losses[name] = t_loss(scales, torch.as_tensor(tune.error_m, dtype=scales.dtype, device=scales.device)).item()
    entry = judged(losses)
    print("loss on Laguna Beach:", {n: round(v, 4) for n, v in losses.items()}, "| judged:", entry)
    report(names, rules, {**networks, "trees": Trees().fit(columns)}, entry, Path("runs") / "retry_examples.png")


if __name__ == "__main__":
    if sys.argv[1:]:
        tables, tune = training_tables(RETRY_TRAIN), scoring_table("Laguna Beach hills")
        for seed in map(int, sys.argv[1:]):
            train(tables, tune, seed, RUNS / f"seed{seed}.pt", epochs=8)
    else:
        main(SPARE)
