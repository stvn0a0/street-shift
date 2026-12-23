import numpy as np
import torch
from scipy.ndimage import gaussian_filter

from streetshift.match import match
from streetshift.pairs import warp


def ground(side=700, seed=1):
    noise = np.random.default_rng(seed).normal(size=(side, side))
    img = gaussian_filter(noise, 1.5)
    return (128 + 40 * img / img.std()).clip(1, 255).astype(np.float32)


def centers(side=700, step=64, margin=100):
    g = np.arange(margin, side - margin, step)
    x, y = np.meshgrid(g, g)
    return x.ravel(), y.ravel()


def test_recovers_known_shift():
    a = ground()
    b = warp(a, lambda x, y: (torch.full_like(x, 3.3), torch.full_like(y, -7.6)))
    x, y = centers()
    m = match(a, b, x, y)
    assert np.abs(np.median(m.shift - [3.3, -7.6], axis=0)).max() < 0.05
    assert np.median(np.abs(m.shift - [3.3, -7.6])) < 0.05


def test_blank_patch_is_finite_and_untrusted():
    a, b = ground(), ground()
    b[200:500, 200:500] = 0
    m = match(a, b, [350], [350])
    assert np.isfinite(m.shift).all() and np.isfinite(m.score_map).all()
    assert m.ratio[0] <= 1.05


def test_score_map_is_centered_on_the_peak():
    a = ground()
    b = warp(a, lambda x, y: (torch.full_like(x, 12.0), torch.full_like(y, 9.0)))
    m = match(a, b, *centers())
    assert m.score_map.shape[1:] == (41, 41)
    np.testing.assert_allclose(m.score_map[:, 20, 20], 1, atol=1e-5)
    assert (m.score_map <= 1 + 1e-5).all()


def test_window_outside_the_photo_is_refused():
    import pytest

    with pytest.raises(ValueError, match="outside the photo"):
        match(ground(), ground(), [30], [350])
