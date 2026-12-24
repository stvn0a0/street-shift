import numpy as np
import pytest

from streetshift import quake
from streetshift.fetch import PX
from streetshift.pairs import warp
from streetshift.quake import Trace, across_pairs, far_enough, jumps, places, read_trace, same_flight, same_side_pairs, width_from_pairs
from streetshift.slide import measure_at
from tests.test_slide import A, Flat, SIZE


def fault_photo(east_m, south_m):
    """The west half moves, the east half doesn't, and the whole photo is tilted by 0.3 m from side to side."""
    west = lambda x: (x < SIZE / 2) * 1.0
    tilt = lambda x: 0.3 / PX * (x - SIZE / 2) / SIZE
    return warp(A, lambda x, y: (west(x) * east_m / PX + tilt(x), west(x) * south_m / PX + tilt(x)))


def measured(photo, x):
    y = np.arange(900, 1500, 100)
    return measure_at(A, photo, np.full(len(y), x), y)


@pytest.mark.parametrize("east,south", [(3.0, 0.0), (0.0, 3.0), (-2.0, 1.5)])
def test_known_jump_comes_back(east, south):
    photo = fault_photo(east, south)
    j = jumps(measured(photo, 1200 - 333), measured(photo, 1200 + 333), Flat(0.3, 0.3), 1.0)
    assert j.answered.all() and np.abs(j.moved_m - [east, south]).max() < 0.15


def test_same_side_pairs_see_no_jump():
    photo = fault_photo(3.0, 3.0)
    j = jumps(measured(photo, 1500), measured(photo, 1900), Flat(0.3, 0.3), 1.0)
    assert np.abs(j.moved_m).max() < 0.15


def test_bar_is_the_two_bars_combined():
    a = b = measured(A, 1200)
    j = jumps(a, b, Flat(0.3, 0.4), 2.0)
    np.testing.assert_allclose(j.bars, np.tile([0.6 * 2**0.5, 0.8 * 2**0.5], (len(a), 1)))
    unequal = jumps(a, b, TwoSizes(a, 0.6, 0.8), 1.0)
    np.testing.assert_allclose(unequal.bars, 1.0)


class TwoSizes:
    def __init__(self, first, small, large):
        self.first, self.small, self.large, self.calls = first, small, large, 0

    def bars(self, t):
        self.calls += 1
        return np.full((len(t), 2), self.small if self.calls == 1 else self.large)


def test_wide_bars_blank_and_far_shifts_are_refused():
    t = measured(A, 1200)
    assert not jumps(t, t, Flat(0.3, 1.2), 1.0).answered[:, 1].any()  # 1.2 twice is 1.7
    assert jumps(t, t, Flat(0.3, 1.2), 1.0).answered[:, 0].all()
    far = measured(A, 1200)
    far.shift[0] = [17, 0]
    far.ratio[1] = 0
    assert jumps(far, t, Flat(), 1.0).answered.all(1).tolist() == [False, False, True, True, True, True]


def test_different_flights_are_refused():
    before, after = np.ones((1000, 1000), np.uint8), np.ones((1000, 1000), np.uint8)
    after[:, 500:] = 2
    a, b = np.array([[200, 500], [200, 500], [480, 500]]), np.array([[400, 500], [800, 500], [300, 500]])
    assert same_flight([before, after], a, b).tolist() == [True, False, False]  # the last patch reaches over the seam
    before[500, 400] = 0  # a hole in the photo
    assert not same_flight([before, after], a, b)[0]


LINE = np.array([[1000.0, 0.0], [3000.0, 4000.0]])


def test_places_follow_the_main_rupture():
    side = Trace(main=[LINE, np.array([[1400.0, 0.0], [1500.0, 200.0]])], every=[LINE])
    xy, across = places(side, 200)
    along = np.array([2000, 4000]) / np.hypot(2000, 4000)
    assert abs(across @ along) < 0.03 and across[0] > 0  # from the west side to the east side
    off = np.abs((xy - LINE[0]) @ [along[1], -along[0]])
    assert len(xy) == pytest.approx(22, abs=1) and off.max() < 1  # the longer line wins
    west, east = across_pairs(xy, across)
    np.testing.assert_allclose(np.hypot(*(east - west).T), 400)
    np.testing.assert_allclose((east + west) / 2, xy)


def test_same_side_pairs_keep_away_from_every_rupture():
    other = np.array([[3000.0, 1000.0], [3000.0, 1500.0]])
    trace = Trace(main=[LINE], every=[LINE, other])
    _, across = places(trace, 200)
    west, east = same_side_pairs(trace, across, (-2000, -1000, 6000, 5000))
    assert len(west) > 50
    assert far_enough(trace, west, 600).all() and far_enough(trace, east, 600).all()
    np.testing.assert_allclose(np.hypot(*(east - west).T), 400)
    assert not far_enough(trace, np.array([[3000.0, 1200.0]]), 600)[0]


def test_trace_is_read_from_its_file(tmp_path):
    row = lambda strand, sense, at: (f'<Placemark><ExtendedData><SchemaData><SimpleData name="Strand">{strand}</SimpleData>'
                                     f'<SimpleData name="SlipSense">{sense}</SimpleData></SchemaData></ExtendedData>'
                                     f"<LineString><coordinates>{at},0 -117.6,35.8,0</coordinates></LineString></Placemark>")
    path = tmp_path / "t.kml"
    path.write_text('<kml xmlns="http://www.opengis.net/kml/2.2"><Document>' + row(1, 1, "-117.61,35.81") + row(7, 1, "-117.62,35.82")
                    + row(1, 3, "-117.63,35.83") + "</Document></kml>")
    t = read_trace(path)
    assert len(t.main) == 1 and len(t.every) == 3
    assert abs(t.main[0][1, 0] - 445767) < 500 and abs(t.main[0][1, 1] - 3961900) < 500


def pairs_with(error, bar=0.3, n=400):
    t = measured(A, 1200)
    from streetshift.quake import Jump
    rng = np.random.default_rng(0)
    size = np.full((n, 2), bar)
    return Jump(rng.normal(size=(n, 2)) * error, size, np.ones((n, 2), bool))


def test_width_never_shrinks():
    assert width_from_pairs(pairs_with(0.01), 3.2).width == 3.2


def test_width_grows_until_each_direction_holds():
    p = pairs_with(np.array([0.05, 0.25]))
    found = width_from_pairs(p, 3.2)
    assert 3.2 < found.width <= 6 and min(found.share) >= 0.9


def test_width_gives_up_above_six():
    assert width_from_pairs(pairs_with(3.0), 3.2).width is None


def test_a_direction_with_few_pairs_gives_no_answers():
    p = pairs_with(0.05)
    p.usable[60:, 0] = False
    found = width_from_pairs(p, 3.2)
    assert found.width == 3.2 and found.ways == (False, True)


def test_places_with_a_second_rupture_are_marked():
    up = lambda x: np.array([[x, -5000.0], [x, 5000.0]])
    xy, across = np.array([[0.0, 0.0]]), np.array([1.0, 0.0])
    marked = lambda *more: bool(quake.split_places(quake.Trace([up(0)], [up(0), *map(up, more)]), xy, across)[0])
    assert not marked() and not marked(400)
    assert marked(100)  # between the patches
    assert marked(230)  # through the east patch
