import numpy as np

from streetshift.match import match
from streetshift.pairs import add_shift
from tests.test_match import centers, ground


def test_both_photos_resampled():
    img = ground(300)
    for seed in range(20):
        pair = add_shift(img, img, seed, deform=False)
        assert np.abs(pair.a - img).mean() > 0.1 and np.abs(pair.b - img).mean() > 0.1


def test_true_shift_is_exact():
    # 0.1 pixel is 6 cm. Resampling both photos and the matcher's edge weighting each leave a few
    # hundredths of a pixel, even for a perfect shift; real errors are 5 times larger or more.
    img = ground()
    x, y = centers()
    for seed in range(6):
        pair = add_shift(img, img, seed, deform=False)
        diff = match(pair.a, pair.b, x, y).shift - pair.true_shift(x, y)
        assert np.median(np.abs(diff)) < 0.1


def test_true_shift_is_exact_when_deformed():
    img = ground(1400)
    x, y = centers(1400)
    pair = add_shift(img, img, 3, deform=True)
    true = pair.true_shift(x, y)
    ok = np.isfinite(true).all(1)
    diff = match(pair.a, pair.b, x[ok], y[ok]).shift - true[ok]
    assert ok.sum() > 100
    assert np.median(np.abs(diff)) < 0.25


def test_large_shifts_marked():
    img = ground(1400)
    x, y = centers(1400)
    seen = 0
    for seed in range(12):
        true = add_shift(img, img, seed, deform=True).true_shift(x, y)
        good = np.isfinite(true).all(1)
        assert (np.abs(true[good]) <= 16).all()
        seen += (~good).sum()
    assert seen > 0


def test_same_seed_same_pair():
    img = ground(300)
    one, two = (add_shift(img, img, 7, deform=True) for _ in range(2))
    np.testing.assert_array_equal(one.b, two.b)


def test_either_photo_can_get_the_big_move():
    img = ground(300)
    moved_a = [add_shift(img, img, s, deform=False).moved == "a" for s in range(40)]
    assert 8 < sum(moved_a) < 32


def test_sliding_ground_moves_on_its_own_and_is_exact():
    img = ground(3000)
    x, y = centers(3000)
    pair = add_shift(img, img, 5, deform=False, slide=True)
    true = pair.true_shift(x, y)
    ok = np.isfinite(true).all(1)
    spread = np.hypot(*(true[ok] - np.median(true[ok], 0)).T)
    assert spread.max() > 2  # some ground really moves differently
    diff = match(pair.a, pair.b, x[ok], y[ok]).shift - true[ok]
    assert np.median(np.abs(diff)) < 0.1
