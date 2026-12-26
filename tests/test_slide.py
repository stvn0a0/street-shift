import dataclasses

import numpy as np
import pytest
import torch

from streetshift.areas import Area, bounds
from streetshift.dataset import MARGIN, STEP, grid_points
from streetshift.fetch import PX, SIDE, shape_of
from streetshift.nearby import TwoWay
from streetshift.pairs import add_inside, warp
from streetshift.slide import answer_each, measure_at, measure_grid
from tests.tables import made_up
from tests.test_match import ground as picture
from tests.test_nearby import still

SIZE = 2400
A = picture(SIZE)
LOW, HIGH = 900, 1500  # the block that moves, pixels


class Flat:
    def __init__(self, east=0.5, south=0.3):
        self.size = east, south

    def bars(self, t):
        return np.where(t.blank[:, None], np.inf, np.tile(self.size, (len(t), 1)))


def block(x, y):
    return ((x > LOW) & (x < HIGH) & (y > LOW) & (y < HIGH)) * 1.0


def moved(east_m=0.0, south_m=4.0, tilt=0.0):
    return warp(A, lambda x, y: (block(x, y) * east_m / PX + tilt * (x - SIZE / 2) / SIZE, block(x, y) * south_m / PX))


def split(t):
    deep = 80  # patches wholly inside or outside the block
    inside = (np.abs(t.x - 1200) < 300 - deep) & (np.abs(t.y - 1200) < 300 - deep)
    outside = (np.abs(t.x - 1200) > 300 + deep) | (np.abs(t.y - 1200) > 300 + deep)
    return inside, outside


def rows(t, keep):
    from streetshift.nearby import rows as some

    return some(t, keep)


def test_known_move_comes_back():
    t = measure_grid(A, moved(tilt=3.0))
    inside, outside = split(t)
    r = answer_each(rows(t, inside), rows(t, outside), Flat(), 1.0)
    assert inside.sum() >= 9 and r.answered.all()
    assert np.abs(r.moved_m - [0, 4.0]).max() < 0.1


def test_moving_block_does_not_change_the_tilt():
    t, u = measure_grid(A, moved(0, 0)), measure_grid(A, moved(1.0, 4.0))
    inside, outside = split(t)
    still, moving = (answer_each(rows(v, inside), rows(t, outside), Flat(), 1.0) for v in (t, u))
    np.testing.assert_allclose(moving.moved_m - still.moved_m, u.error_m[inside] - t.error_m[inside], atol=1e-9)


def test_directions_are_refused_separately():
    t = measure_grid(A, moved())
    inside, outside = split(t)
    rule = Flat()
    rule.bars = lambda t: np.stack([np.where(np.maximum(abs(t.x - 1200), abs(t.y - 1200)) < 300, 1.6, 0.5), np.full(len(t), 0.3)], 1)
    r = answer_each(rows(t, inside), rows(t, outside), rule, 1.0)
    assert not r.answered[:, 0].any() and r.answered[:, 1].all()


def test_too_far_refuses_both_directions():
    t = measure_grid(A, moved())
    inside, outside = split(t)
    target = rows(t, inside)
    target.shift[0] = [16.1, 0]
    assert not answer_each(target, rows(t, outside), Flat(), 1.0).answered[0].any()


def test_one_sided_ground_refuses_everything():
    t = measure_grid(A, moved())
    inside, _ = split(t)
    r = answer_each(rows(t, inside), rows(t, t.x < 500), Flat(), 1.0)
    assert not r.answered.any() and r.reason


def test_photos_that_cannot_be_lined_up_refuse_everything():
    """With no clear match on the still ground, the photos' own 0.6 m offset would be reported as movement."""
    target, ground = made_up(1), still(0.01)
    target.x[:] = target.y[:] = SIDE // 2
    for t in (target, ground):
        t.shift[:], t.error_m[:] = [0, 1], [0, PX]
    clear = answer_each(target, ground, Flat(0.4, 0.4), 3.2)
    assert clear.answered.all() and np.abs(clear.moved_m).max() < 0.01
    ground.ratio[:] = 1.2
    r = answer_each(target, ground, Flat(0.4, 0.4), 3.2)
    assert not r.answered.any() and "clear" in r.reason


def test_points_match_the_grid():
    b = moved()
    t = measure_grid(A, b)
    pick = np.flatnonzero((t.x % 5 == 1) | (t.x == t.x.min()) | (t.y == t.y.max()))[:60]
    p = measure_at(A, b, t.x[pick], t.y[pick])
    for name in ("shift", "error_m", "ratio", "back_px", "neighbor_px", "wide_signs"):
        np.testing.assert_allclose(getattr(p, name), getattr(t, name)[pick], atol=1e-4, err_msg=name)


def test_points_may_lie_between_grid_points():
    p = measure_at(A, moved(), [1200.4, 1183], [1200, 1217.6])
    assert np.abs(p.error_m - [0, 4.0]).max() < 0.1


def test_edge_sea_and_blank_say_cannot_tell():
    empty = A.copy()
    empty[1000:1400, 1000:1400] = 100
    b = moved(0, 0)
    b[1000:1400, 1000:1400] = 100
    x, y = np.array([MARGIN - 1, 1200, 300, 600, -50]), np.array([800, 1200, 300, 600, 9000])
    p = measure_at(empty, b, x, y, land=np.array([True, True, False, True, True]))
    assert p.blank.tolist() == [True, True, True, False, True]
    t = measure_grid(empty, b)
    r = answer_each(p, rows(t, split(t)[1]), Flat(), 1.0)
    assert r.answered.all(1).tolist() == [False, False, False, True, False]
    assert np.isfinite(r.moved_m[3]).all()


def test_movement_is_added_only_inside():
    pair = add_inside(A, A, 5, block)
    x, y = grid_points(A.shape)
    true = pair.true_shift(x, y)
    t = measure_grid(pair.a, pair.b)
    inside, outside = split(t)
    np.testing.assert_allclose(true[outside], 0, atol=1e-9)
    known = np.isfinite(true).all(1)
    assert np.hypot(*true[inside & known].T).min() > 0.5
    left = t.shift - np.median(t.shift[outside], axis=0) - true
    assert np.median(np.abs(left[inside & known])) < 0.25


def test_wide_area_has_its_own_size():
    wide = Area("Somewhere wide", -118.3, 34.215, "slide", (5600, 4800))
    _, x0, y0, x1, y1 = bounds(wide)
    assert (x1 - x0, y1 - y0) == (5600, 4800) and shape_of(wide) == (8000, 9333)
    assert shape_of(Area("Small", -118.3, 34.215, "test")) == (5000, 5000)


def test_points_match_the_grid_where_things_move():
    b = moved(1.0, 4.0)
    t = measure_grid(A, b)
    pick = np.flatnonzero(np.abs(np.maximum(abs(t.x - 1200), abs(t.y - 1200)) - 300) < 100)
    p = measure_at(A, b, t.x[pick], t.y[pick])
    assert t.wide_signs[pick].max() > 3
    np.testing.assert_allclose(p.wide_signs, t.wide_signs[pick], atol=1e-4)
    np.testing.assert_allclose(p.neighbor_px, t.neighbor_px[pick], atol=1e-4)


def test_bars_are_the_rule_times_the_width():
    t = measure_grid(A, moved())
    inside, outside = split(t)
    r = answer_each(rows(t, inside), rows(t, outside), Flat(0.3, 0.2), 2.5)
    assert r.width == 2.5
    np.testing.assert_allclose(r.bars, np.tile([0.75, 0.5], (inside.sum(), 1)))


def test_no_markers_at_all_is_not_a_crash():
    assert len(measure_at(A, A, [], []).x) == 0
