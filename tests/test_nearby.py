import dataclasses

import numpy as np
import pytest

from streetshift.dataset import grid_points, plane_at
from streetshift.fetch import PX, SIDE
from streetshift.nearby import MAX_STRETCH, MIN_STILL, RING_M, TwoWay, level, nearby_scale, split_ground, stretch, why_not
from tests.tables import made_up


def ground(seed=0, spread=(0.3, 0.3), versions=8):
    """One whole hill, eight versions, with errors of a known spread east and south."""
    x, y = grid_points((SIDE, SIDE))
    n = len(x) * versions
    t = made_up(n, seed)
    rng = np.random.default_rng(seed + 1)
    return dataclasses.replace(t, x=np.tile(x, versions), y=np.tile(y, versions), error_m=rng.normal(size=(n, 2)) * spread,
                               wide_signs=rng.uniform(0.1, 1.0, (n, 6)))


def some(t, keep):
    return dataclasses.replace(t, **{f.name: getattr(t, f.name)[keep] for f in dataclasses.fields(t) if getattr(t, f.name) is not None})


class Flat:
    def __init__(self, size=0.5):
        self.size = size

    def bars(self, t):
        return np.where(t.blank[:, None], np.inf, np.full((len(t), 2), self.size))


def still(spread, seed=0):
    t = ground(seed, (spread, spread))
    return some(t, split_ground(t)[1])


def test_directions_get_their_own_bars():
    bars = TwoWay().fit([ground(spread=(3, 1))]).bars(ground(5))  # large, so the 5 cm floor hardly counts
    assert np.median(bars[:, 0] / bars[:, 1]) == pytest.approx(3, rel=0.2)


def test_bars_follow_the_warning_signs():
    t = ground()
    t.error_m[:] *= t.wide_signs[:, :1] * 3
    bars = TwoWay().fit([t]).bars(t)
    assert bars[t.wide_signs[:, 0] > 0.9].mean() > 2 * bars[t.wide_signs[:, 0] < 0.2].mean()


def test_each_hill_weighs_the_same():
    small, large = ground(1, (1, 1), versions=2), ground(2, (0.1, 0.1))
    both = np.median(TwoWay().fit([small, large]).bars(large))
    swapped = np.median(TwoWay().fit([ground(1, (1, 1)), ground(2, (0.1, 0.1), versions=2)]).bars(large))
    assert both == pytest.approx(swapped, rel=0.1)


def test_blank_patches_get_no_bars_and_teach_nothing():
    t = ground()
    clean = TwoWay().fit([some(t, np.arange(len(t)) % 7 != 0)]).bars(t)
    t.ratio[::7] = 0
    t.error_m[::7] = 50
    bars = TwoWay().fit([t]).bars(t)
    assert np.isinf(bars[::7]).all()
    np.testing.assert_allclose(bars[1::7], clean[1::7])


def test_signs_beyond_training_count_as_the_worst_seen():
    t, odd = ground(), ground(3)
    t.error_m[:] *= t.wide_signs[:, :1] * 3
    rule = TwoWay().fit([t])
    odd.wide_signs[:, 0] = 1.0
    seen = rule.bars(odd)
    odd.wide_signs[:, 0] = 1000.0
    np.testing.assert_allclose(rule.bars(odd), seen, rtol=0.01)


def test_bad_ground_widens():
    easy, hard = nearby_scale(still(0.15), Flat(), 1.0), nearby_scale(still(0.45), Flat(), 1.0)
    assert easy == 1.0 and 1.6 < hard < 2.0


def test_good_ground_never_narrows_below_usual():
    assert nearby_scale(still(0.01), Flat(), 2.4) == 2.4


def test_the_usual_width_must_keep_the_promise_too():
    """Wider bars can pass the 1.5 m limit. The answers that are left must still be enough, and right."""
    assert nearby_scale(still(0.01), Flat(0.5), 3.0) == 3.0
    assert nearby_scale(still(0.01), Flat(0.5), 3.2) is None  # 1.6 m bars: no answers at all
    assert nearby_scale(still(0.01), Flat(0.8), 2.0) is None
    t, rule = still(0.01), Flat()
    t.error_m[:100] = 5
    rule.bars = lambda t: np.where((np.arange(len(t)) < 100)[:, None], 0.3, 1.0) * np.ones((1, 2))
    assert nearby_scale(t, rule, 1.0) == 1.0
    assert nearby_scale(t, rule, 2.0) is None  # only the 100 wrong ones still answer


def test_scattered_moving_patches_only_widen():
    t = still(0.1)
    before = nearby_scale(t, Flat(), 1.0)
    t.error_m[::4] += 0.9
    assert nearby_scale(t, Flat(), 1.0) > before


def test_too_little_ground_refuses():
    t = still(0.1)
    places = np.random.default_rng(0).permutation(np.unique(t.x * 10_000 + t.y))
    here = lambda n: some(t, np.isin(t.x * 10_000 + t.y, places[:n]))
    assert MIN_STILL == 500
    assert nearby_scale(here(500), Flat(), 1.0) == 1.0
    assert nearby_scale(here(499), Flat(), 1.0) is None and "too little" in why_not(here(499))


def test_blank_ground_does_not_count_as_ground():
    t = still(0.1)
    t.ratio[t.x * 10_000 + t.y != t.x[0] * 10_000 + t.y[0]] = 0
    assert "too little" in why_not(t)


def test_hopeless_ground_refuses():
    assert nearby_scale(still(5.0), Flat(), 1.0) is None


def test_a_handful_of_lucky_answers_is_not_enough():
    t = still(5.0)
    t.error_m[:40] = 0
    rule = Flat()
    rule.bars = lambda t: np.where((np.arange(len(t)) < 40)[:, None], 0.1, 1.4)
    assert nearby_scale(t, rule, 1.0) is None


def test_middle_and_ring():
    t = ground()
    middle, ring = split_ground(t)
    off = np.stack([t.x - SIDE / 2, t.y - SIDE / 2], 1) * PX
    assert np.abs(off[middle]).max() <= 750 and middle.sum() == 8 * (np.abs(off[: len(t) // 8]).max(1) <= 750).sum()
    assert np.abs(off[ring]).max(1).min() > 850
    assert np.flatnonzero(ring).min() >= 6 * len(t) // 8  # only the two plain versions


def test_south_is_left_out():
    t = ground()
    assert (t.y[split_ground(t)[1]] - SIDE / 2).max() * PX <= 850


def test_tilt_is_taken_out():
    t = ground(spread=(0.1, 0.1))
    tilt = np.array([[0.8, -0.3], [0.5, 0.2], [-0.4, 0.6]])
    t.error_m[:] += plane_at(tilt, t.x, t.y) * PX
    left = level(t, split_ground(t)[1]).error_m
    assert np.abs(left[split_ground(t)[0]].mean(0)).max() < 0.02


def test_middle_cannot_change_its_own_scale():
    t = ground()
    middle, ring = split_ground(t)
    odd = dataclasses.replace(t, error_m=t.error_m.copy())
    odd.error_m[~ring] = np.random.default_rng(9).normal(size=((~ring).sum(), 2)) * 9
    a, b = level(t, ring), level(odd, ring)
    np.testing.assert_array_equal(a.error_m[ring], b.error_m[ring])
    np.testing.assert_allclose(t.error_m - a.error_m, odd.error_m - b.error_m, atol=1e-9)
    assert nearby_scale(some(a, ring), Flat(), 1.0) == nearby_scale(some(b, ring), Flat(), 1.0)


def test_ground_on_one_side_refuses():
    """A tilt fitted on one strip and carried across the middle can be a meter off, and the strip itself still looks fine."""
    t = still(0.1)
    east, south = (t.x - SIDE / 2) * PX, (t.y - SIDE / 2) * PX
    north, west, right = south < -RING_M, east < -RING_M, east > RING_M
    for side in (north, west, right):
        assert stretch(some(t, side)) > 10
        assert "one side" in why_not(some(t, side)) and nearby_scale(some(t, side), Flat(), 1.0) is None
    for two in (north | west, north | right, west | right):
        assert stretch(some(t, two)) < MAX_STRETCH and why_not(some(t, two)) is None


def test_ground_in_one_line_refuses():
    """A line of places says nothing about the tilt across it, however many places there are."""
    along = np.arange(len(still(0.1))) % 500 * 10
    for x, y in ((along, 0 * along + 2500), (0 * along + 1200, along), (along, along), (along, 5000 - along)):
        t = dataclasses.replace(still(0.1), x=x, y=y)
        assert "line" in why_not(t) and nearby_scale(t, Flat(), 1.0) is None


def test_the_tilt_needs_clear_matches_that_are_spread_out():
    """Only clear matches are used to line the photos up, so the unclear ones around them don't help."""
    t = still(0.1)
    t.ratio[t.y != t.y[0]] = 1.2
    assert (t.ratio > 1.5).sum() > 100 and "line" in why_not(t)
    t.ratio[:] = 1.2
    assert "clear" in why_not(t) and nearby_scale(t, Flat(), 1.0) is None


def test_ground_all_moving_together_cannot_be_seen():
    """A known limit: moves are measured against the ground around, so if all of that moves as one, the answer shifts with it."""
    t = ground(spread=(0.1, 0.1))
    middle, ring = split_ground(t)
    t.error_m[ring] += [1.2, 0]
    flat = level(t, ring)
    assert nearby_scale(some(flat, ring), Flat(), 1.0) == 1.0
    assert np.median(flat.error_m[middle, 0]) == pytest.approx(-1.2, abs=0.05)


def test_stretch_can_be_asked_for_other_places():
    t = still(0.1)
    here = stretch(t, np.array([SIDE / 2]), np.array([SIDE / 2]))
    assert here < stretch(t) < stretch(t, np.array([SIDE / 2]), np.array([SIDE * 2.0]))
    assert "one side" in why_not(t, (np.array([0.0]), np.array([SIDE * 3.0])))
