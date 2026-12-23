import numpy as np
from scipy.ndimage import gaussian_filter

from eval.matchers import plain_correlation, tiles


def test_plain_correlation_finds_a_whole_pixel_shift():
    ground = gaussian_filter(np.random.default_rng(0).normal(size=(400, 400)), 2) * 200 + 120
    a, b = ground[20:380, 20:380], ground[13:373, 25:385]  # photo b's ground sits 5 west, 7 south
    got = plain_correlation(a, b, np.array([150, 200]), np.array([170, 210]))
    assert np.abs(got - [-5, 7]).max() < 0.2


def test_each_point_sits_well_inside_its_tile():
    x, y = np.meshgrid(np.arange(88, 4912, 64), np.arange(88, 4912, 64))
    x, y = x.ravel(), y.ravel()
    seen = np.zeros(len(x), int)
    for left, top, which in tiles(x, y, (5000, 5000)):
        assert 0 <= left <= 5000 - 1024 and 0 <= top <= 5000 - 1024
        assert ((x[which] - left >= 64) & (x[which] - left <= 960)).all()
        assert ((y[which] - top >= 64) & (y[which] - top <= 960)).all()
        seen[which] += 1
    assert (seen == 1).all()
