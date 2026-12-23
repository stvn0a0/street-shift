"""Choose the simple rule and its scale on areas nothing has learned from: python -m eval.set_bars"""

import json
import sys
from pathlib import Path

import numpy as np

from eval.early_look import TRAIN
from streetshift.areas import AREAS
from streetshift.bars import answer, coverage, find_scale
from streetshift.dataset import Table, build, join
from streetshift.early import BY_NAME, SEED, training_tables
from streetshift.rivals import RIVALS

YEARS, VERSIONS = (2022, 2024), 8
CHOICE = Path("docs/results/bars.json")
CANDIDATES, TIE = ("logistic", "neighbors"), 0.01


def mixed_table(name: str) -> Table:
    """Eight versions of one area: two stretched, two stretched and sliding, two sliding, two plain."""
    return build(BY_NAME[name], YEARS, VERSIONS, 0.5, SEED, slide_share=0.5)


def fitted_rules() -> tuple[dict, Table]:
    columns = join(training_tables(TRAIN))
    return {name: make().fit(columns) for name, make in RIVALS.items()}, columns


def pick(shares: dict[str, float]) -> str:
    """Logistic, unless neighbors can answer more than one percentage point more."""
    return "neighbors" if shares.get("neighbors", 0) > shares.get("logistic", 0) + TIE else "logistic"


def main(names: list[str], out: Path | None) -> None:
    rules, _ = fitted_rules()
    t = join([mixed_table(n) for n in names])
    scales, shares = {}, {}
    print(f"{' and '.join(names)}: {len(t)} matches")
    for name, rule in rules.items():
        try:
            scales[name] = find_scale(t, rule)
        except ValueError as problem:
            print(f"  {name:10s} {problem}")
            continue
        a = answer(t, rule, scales[name])
        shares[name] = float(a.answered.mean())
        east, south = np.median(a.bars[a.answered], axis=0)
        print(f"  {name:10s} scale {scales[name]:.2f} | answers {shares[name]:.1%} | inside {coverage(t, a):.1%}"
              f" | middle bar {east:.2f} m east-west, {south:.2f} m north-south")
    if not any(name in scales for name in CANDIDATES):
        raise SystemExit("neither candidate can keep the promise: stop and ask")
    chosen = pick(shares)
    print("chosen:", chosen)
    if out:
        out.write_text(json.dumps(dict(rule=chosen, scales=scales), indent=1) + "\n")


if __name__ == "__main__":
    if sys.argv[1:]:
        main(sys.argv[1:], None)  # a dry run
    else:
        main([a.name for a in AREAS if a.split == "calibrate"], CHOICE)
