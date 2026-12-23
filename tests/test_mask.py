import numpy as np
from shapely.geometry import box

from streetshift.mask import usable

X0, Y1 = 500000.0, 3700000.0
SHAPE = (500, 500)  # 300 m x 300 m at 0.6 m


def at(mask, east, south):
    return mask[int(south / 0.6), int(east / 0.6)]


def test_mask_buffers_landslide():
    slide = box(X0, Y1 - 300, X0 + 100, Y1)  # the western 100 m
    ok = usable([slide], np.full((30, 30), 200.0), (X0, Y1), SHAPE)
    assert not at(ok, 50, 150)
    assert not at(ok, 140, 150)  # 40 m away
    assert at(ok, 160, 150)  # 60 m away


def test_mask_drops_sea():
    height = np.full((30, 30), 200.0)  # 10 m cells
    height[:, :10] = 8.0
    height[:, 10:20] = 8.5
    ok = usable([], height, (X0, Y1), SHAPE)
    assert not at(ok, 50, 150)
    assert at(ok, 150, 150)


def test_unknown_height_is_not_usable():
    ok = usable([], np.full((30, 30), np.nan), (X0, Y1), SHAPE)
    assert not ok.any()
