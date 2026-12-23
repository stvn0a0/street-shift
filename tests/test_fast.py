import numpy as np
import pytest
import torch

from streetshift.fast import match
from streetshift.pairs import warp
from tests.test_match import centers, ground


def test_known_shift():
    a = ground()
    b = warp(a, lambda x, y: (torch.full_like(x, 7.3), torch.full_like(y, -4.6)))
    m = match(a, b, *centers())
    assert np.abs(m.shift - [7.3, -4.6]).max() < 0.1
    np.testing.assert_allclose(m.score_map[:, 20, 20], 1, atol=1e-5)


def test_blank_is_no_answer():
    a, b = ground(), ground()
    b[200:500, 200:500] = 0
    m = match(a, b, [350], [350])
    assert (m.shift == 0).all() and m.ratio[0] == 0 and np.isfinite(m.score_map).all()


@pytest.mark.parametrize("x, y", [(63, 300), (300, 63), (10_000, 300)])
def test_edge_patch_is_refused(x, y):
    with pytest.raises(ValueError, match="patch reaches outside the photo"):
        match(ground(), ground(), [x], [y])


def test_no_patches():
    m = match(ground(), ground(), [], [])
    assert m.shift.shape == (0, 2) and m.ratio.shape == (0,) and m.score_map.shape == (0, 41, 41)


def test_agrees_on_made_up_ground():
    from eval.agree import compare

    a = ground(1100)
    b = np.roll(a, (5, -9), (0, 1)) + np.random.default_rng(4).normal(0, 25, a.shape).astype(np.float32)
    b[300:800, 420:500] = 0  # many patches lose half their ground
    x, y = np.meshgrid(np.arange(64, 1037, 64), np.arange(64, 1037, 64))
    r = compare(a, b, x.ravel(), y.ravel())
    assert r["patches"] >= 200 and r["agree"] == 1.0, r["exceptions"]
    assert r["ratio_gap"] < 0.01


@pytest.mark.parametrize("xs, ys", [([300] * 6, [300]), ([300], [300, 310]), ([[300]], [[300]])])
def test_uneven_points_are_refused(xs, ys):
    with pytest.raises(ValueError, match="one x and one y for every patch"):
        match(ground(), ground(), xs, ys)


@pytest.mark.parametrize("far", [2**31 + 300, float("nan")])
def test_impossible_points_are_refused(far):
    with pytest.raises(ValueError, match="patch reaches outside the photo"):
        match(ground(), ground(), [far], [300])


def test_first_use_from_many_threads_builds_once(monkeypatch):
    """The library must be ready before the threads start, or they all build it at the same time."""
    import threading

    from core import build
    from streetshift import fast

    callers = []
    monkeypatch.setattr(fast, "library", lambda: callers.append(threading.current_thread()) or build.library())
    a, g = ground(), np.arange(64, 637, 32)
    x, y = np.meshgrid(g, g)
    match(a, a, x.ravel(), y.ravel())
    assert callers and set(callers) == {threading.main_thread()}
