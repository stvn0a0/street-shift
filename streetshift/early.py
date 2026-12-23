"""Build the tables used before the real test: python -m streetshift.early"""

import numpy as np

from streetshift.areas import AREAS
from streetshift.dataset import build

SEED = 20261222
EARLY_TRAIN = ("Topanga", "Hollywood Hills", "Whittier hills")
BY_NAME = {a.name: a for a in AREAS}


def training_tables(names) -> list:
    return [build(BY_NAME[n], years, 8, 0.5, SEED, slide_share=0.5) for n in names for years in ((2020, 2022), (2022, 2024))]


def scoring_table(name: str, sliding: bool = False):
    return build(BY_NAME[name], (2022, 2024), 2, 0.0, SEED, slide_share=float(sliding))


def describe(name: str, t) -> None:
    e, n = np.abs(t.error_m).T
    print(f"{name:22s} rows {len(t):6d} | miss median {np.median(t.miss_m):.2f} m, 90% {np.percentile(t.miss_m, 90):.2f} m"
          f" | over 1 m {np.mean(t.miss_m > 1):.0%} | east-west 90% {np.percentile(e, 90):.2f}, north-south 90% {np.percentile(n, 90):.2f}", flush=True)


if __name__ == "__main__":
    for name, t in zip([n for n in EARLY_TRAIN for _ in range(2)], training_tables(EARLY_TRAIN)):
        describe(name, t)
    describe("Laguna Beach hills", scoring_table("Laguna Beach hills"))
    describe("Laguna, sliding", scoring_table("Laguna Beach hills", sliding=True))
