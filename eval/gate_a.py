"""Gate A: does the trained network know better than simple rules which matches to trust?"""

from dataclasses import dataclass

import numpy as np

KEEP = 0.6
NEEDED = 0.20


def p90_kept(error: np.ndarray, risk: np.ndarray, keep: float = KEEP) -> float:
    """The 90th-percentile error among the matches this method trusts most."""
    trusted = np.argsort(risk, kind="stable")[: round(keep * len(error))]
    return float(np.quantile(error[trusted], 0.9))


@dataclass
class Result:
    rival: str  # the simple rule that did best on these same matches
    scores: dict[str, float]  # p90_kept in meters for every method
    gain: float  # share by which the network's error is lower than that rule's
    low: float  # 95% interval of the gain
    high: float
    passed: bool


def gate(miss: np.ndarray, block: np.ndarray, rivals: dict[str, np.ndarray], network: np.ndarray,
         n_boot: int = 2000, seed: int = 20261222) -> Result:
    """Compare risks on the same matches. Whole 500 m blocks are redrawn, because neighbors fail together."""
    scores = {name: p90_kept(miss, risk) for name, risk in rivals.items()}
    rival = min(scores, key=scores.get)  # picked on the scoring areas themselves: the harder choice for us
    scores["network"] = p90_kept(miss, network)
    gain = 1 - scores["network"] / scores[rival]
    names, which = np.unique(block, return_inverse=True)
    members = [np.flatnonzero(which == i) for i in range(len(names))]
    rng, gains = np.random.default_rng(seed), []
    for _ in range(n_boot):
        rows = np.concatenate([members[i] for i in rng.integers(0, len(names), len(names))])
        gains.append(1 - p90_kept(miss[rows], network[rows]) / p90_kept(miss[rows], rivals[rival][rows]))
    low, high = np.quantile(gains, [0.025, 0.975])
    return Result(rival, scores, gain, float(low), float(high), bool(gain >= NEEDED and low > 0))
