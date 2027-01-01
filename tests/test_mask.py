import numpy as np
import pytest
from shapely.geometry import box

from streetshift import mask
from streetshift.areas import Area
from streetshift.fetch import Unusable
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


def test_missing_elevations_are_not_saved_as_no_still_ground(tmp_path, monkeypatch):
    hill, height = Area("Made up hill", -118.59, 34.09, "test", (300, 300)), np.full((30, 30), np.nan)
    monkeypatch.setattr(mask, "MASKS", tmp_path)
    monkeypatch.setattr(mask, "area_grid", lambda area: (26911, X0, Y1))
    monkeypatch.setattr(mask, "landslides", lambda *box: [])
    monkeypatch.setattr(mask, "heights", lambda *where: height)
    with pytest.raises(Unusable, match="no elevations for Made up hill"):
        mask.still_ground(hill)
    assert not list(tmp_path.iterdir())
    height[:, 15:] = 200.0  # unknown in the west, as out at sea
    for _ in range(2):  # downloaded, then read back
        ok = mask.still_ground(hill)
        assert not at(ok, 50, 150) and at(ok, 250, 150)


def test_every_page_of_landslides_is_read(monkeypatch):
    shape, asked = dict(type="Polygon", coordinates=[[[0, 0], [1, 0], [1, 1], [0, 0]]]), []
    pages = [dict(features=[dict(geometry=shape), dict(geometry=None)], properties=dict(exceededTransferLimit=True)), dict(features=[dict(geometry=shape)])]
    monkeypatch.setattr(mask, "get_json", lambda url: asked.append(url) or pages.pop(0))
    assert len(mask.landslides(26911, 0, 0, 1, 1)) == 2
    assert [url.split("resultOffset=")[1] for url in asked] == ["0", "2"]
    monkeypatch.setattr(mask, "get_json", lambda url: dict(error="busy"))
    with pytest.raises(RuntimeError, match="gave no answer"):
        mask.landslides(26911, 0, 0, 1, 1)
