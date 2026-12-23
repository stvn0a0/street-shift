import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from streetshift.dataset import Table
from streetshift.rivals import RIVALS


def made_up(n=4000, seed=0):
    """Only back_px says which matches are bad; east errors are three times the south ones."""
    rng = np.random.default_rng(seed)
    bad = rng.random(n) < 0.2
    size = np.where(bad, 4.0, 0.2)
    error = rng.normal(size=(n, 2)) * size[:, None] * [1.0, 1 / 3]
    zeros = np.zeros((n, 2))
    return Table(x=np.arange(n), y=np.arange(n), area=np.full(n, "a"), block=np.full(n, "a/0/0"), shift=zeros, true=zeros,
                 error_m=error, ratio=rng.uniform(1, 5, n), back_px=np.where(bad, rng.uniform(1, 9, n), rng.uniform(0, 0.5, n)),
                 neighbor_px=rng.uniform(0, 5, n), patch_a=None, patch_b=None, score_map=None, wide=None,
                 wide_signs=np.zeros((n, 6))), bad


def test_five_rivals():
    assert list(RIVALS) == ["fixed", "peak", "backward", "neighbors", "logistic"]


def test_risk_order():
    t, _ = made_up()
    for name, column, sign in (("peak", "ratio", -1), ("backward", "back_px", 1), ("neighbors", "neighbor_px", 1)):
        risk = RIVALS[name]().fit(t).risk(t)
        order = np.argsort(getattr(t, column))
        assert (np.diff(risk[order]) * sign >= 0).all(), name


def test_logistic_finds_the_useful_sign():
    train, _ = made_up(seed=0)
    test, _ = made_up(seed=1)
    risk = RIVALS["logistic"]().fit(train).risk(test)
    assert roc_auc_score(test.miss_m > 1, risk) > 0.9


@pytest.mark.parametrize("name", ["backward", "logistic"])
def test_bars_grow_with_risk(name):
    train, _ = made_up(seed=0)
    test, _ = made_up(seed=1)
    rival = RIVALS[name]().fit(train)
    order = np.argsort(rival.risk(test))
    safe, risky = rival.bars(test)[order[:400]].mean(0), rival.bars(test)[order[-400:]].mean(0)
    assert (risky > 3 * safe).all()
    assert risky[0] > 2 * risky[1]  # east and south have their own bars


def test_fixed_gives_everyone_the_same_bar_and_a_random_order():
    t, bad = made_up()
    rival = RIVALS["fixed"]().fit(t)
    assert len(np.unique(rival.bars(t), axis=0)) == 1
    assert abs(roc_auc_score(bad, rival.risk(t)) - 0.5) < 0.05
    np.testing.assert_array_equal(rival.risk(t), rival.risk(t))
