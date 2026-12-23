"""Gate A: does the trained network know better than simple rules which matches to trust?"""

import numpy as np

KEEP = 0.6


def p90_kept(error: np.ndarray, risk: np.ndarray, keep: float = KEEP) -> float:
    """The 90th-percentile error among the matches this method trusts most."""
    trusted = np.argsort(risk, kind="stable")[: round(keep * len(error))]
    return float(np.quantile(error[trusted], 0.9))
