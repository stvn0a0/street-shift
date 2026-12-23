import numpy as np

from eval.gate_a import p90_kept


def test_p90_kept_exact():
    error = np.arange(1.0, 11)
    assert p90_kept(error, risk=error) == np.quantile([1, 2, 3, 4, 5, 6], 0.9)
    assert p90_kept(error, risk=-error) == np.quantile([5, 6, 7, 8, 9, 10], 0.9)
