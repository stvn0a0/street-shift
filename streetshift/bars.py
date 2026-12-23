"""Turn a rule's bars into answers that keep a promise: 90% of the answers given are right, or it says "cannot tell"."""

from dataclasses import dataclass

import numpy as np

from streetshift.dataset import Table
from streetshift.pairs import LIMIT

PROMISE = 0.90
MAX_BAR_M = 1.5  # wider than this, each way, is no use to anyone
SCALES = np.arange(50, 401) / 100


@dataclass
class Answers:
    bars: np.ndarray  # (N, 2) half-widths in meters, east and south
    answered: np.ndarray  # (N,) False means "cannot tell"


def answer(t: Table, rule, scale: float) -> Answers:
    bars = rule.bars(t) * scale
    return Answers(bars, (bars <= MAX_BAR_M).all(1) & (np.abs(t.shift) <= LIMIT).all(1) & ~t.blank)


def inside(t: Table, a: Answers) -> np.ndarray:
    """The true shift lies within both bars at once."""
    return (np.abs(t.error_m) <= a.bars).all(1)


def coverage(t: Table, a: Answers) -> float:
    return float(inside(t, a)[a.answered].mean()) if a.answered.any() else float("nan")


def find_scale(t: Table, rule) -> float:
    """The smallest scaling that keeps the promise on this ground. Wider bars also mean more refusals."""
    return find_even_scale([t], rule)


def find_even_scale(tables: list[Table], rule) -> float:
    """The same over several areas, where each area counts equally however many answers it gives."""
    for scale in SCALES:
        if np.mean([coverage(t, answer(t, rule, scale)) for t in tables]) >= PROMISE:  # no answers at all: never true
            return float(scale)
    raise ValueError(f"no scale up to {SCALES[-1]} puts {PROMISE:.0%} of the answers inside")


def reasons(t: Table, train: Table) -> list[str]:
    """Why a patch may be refused. Names a cause only if that sign is worse than for 90% of training matches."""
    tie, apart = np.quantile(train.ratio, 0.1), np.quantile(train.neighbor_px, 0.9)
    return ["too little to see here" if blank else "two positions score almost the same" if ratio < tie
            else "neighbors disagree" if gap > apart else "the model isn't confident here"
            for blank, ratio, gap in zip(t.blank, t.ratio, t.neighbor_px)]
