import json

import numpy as np
import pytest
from affine import Affine

from streetshift import fetch
from streetshift.areas import Area, bounds
from streetshift.fetch import Unusable, area_grid, flight_map, load_area, mosaic, save

PX = 0.6
X0, Y1 = 366654.0, 3742494.0


def source(img, col, row, off=0.0):
    """img placed with its top-left pixel at (col, row) of the output grid."""
    return img, Affine(PX, 0, X0 + (col + off) * PX, 0, -PX, Y1 - row * PX)


def texture(h, w, seed=0):
    return np.random.default_rng(seed).integers(1, 256, (h, w), dtype=np.uint8)


def test_seam_has_no_hole_or_shift():
    whole = texture(200, 300)
    left, right = source(whole[:, :180], 0, 0), source(whole[:, 150:], 150, 0)
    np.testing.assert_array_equal(mosaic([left, right], (X0, Y1), whole.shape), whole)


def test_years_share_grid():
    whole = texture(120, 120)
    a = mosaic([source(whole, 0, 0)], (X0, Y1), (100, 100))
    b = mosaic([source(whole[10:, 10:], 10, 10)], (X0, Y1), (100, 100))
    np.testing.assert_array_equal(a[10:, 10:], b[10:, 10:])


def test_off_grid_source_rejected():
    with pytest.raises(ValueError, match="photo grids differ"):
        mosaic([source(texture(50, 50), 0, 0, off=0.3)], (X0, Y1), (50, 50))


def test_uncovered_ground_is_zero_and_first_source_wins():
    a, b = np.full((20, 20), 100, np.uint8), np.full((20, 20), 200, np.uint8)
    out = mosaic([source(a, 0, 0), source(b, 10, 0)], (X0, Y1), (20, 40))
    assert (out[:, :20] == 100).all() and (out[:, 20:30] == 200).all() and (out[:, 30:] == 0).all()


def test_source_reaching_past_the_box_is_cropped():
    whole = texture(60, 60)
    np.testing.assert_array_equal(mosaic([source(whole, -10, -5)], (X0, Y1), (40, 40)), whole[5:45, 10:50])


def test_flight_map_matches_the_mosaic():
    whole = texture(60, 100)
    first, second = source(whole[:, :60], 0, 0), source(whole[:, 40:], 40, 0)
    got = flight_map([first, second], [1, 2], (X0, Y1), (60, 110))
    assert (got[:, :60] == 1).all() and (got[:, 60:100] == 2).all() and (got[:, 100:] == 0).all()


def test_no_photos_found_saves_nothing_and_is_asked_again(tmp_path, monkeypatch):
    """A blank photo in the cache would be used from then on, even once the catalog has the real one."""
    hill, found = Area("Made up hill", -118.59, 34.09, "test"), []
    epsg, west, _, _, north = bounds(hill)
    monkeypatch.setattr(fetch, "PHOTOS", tmp_path)
    monkeypatch.setattr(fetch, "photo_files", lambda area, year: found)
    monkeypatch.setattr(fetch, "read_part", lambda f, x0, y1, shape: (np.full(shape, 9, np.uint8), Affine(PX, 0, x0, 0, -PX, y1)))
    (tmp_path / "made-up-hill_grid.json").write_text(json.dumps([epsg, west, north]))
    with pytest.raises(LookupError, match="no 2022 photos of Made up hill"):
        load_area(hill, 2022)
    assert [p.name for p in tmp_path.iterdir()] == ["made-up-hill_grid.json"]
    found.append(dict(id="one", date="2022-05-01"))
    assert (load_area(hill, 2022) == 9).all()


@pytest.fixture
def hill(tmp_path, monkeypatch):
    """A made-up hill whose catalog has one photo. Returns it with the share of its width that the photo covers, which a test may change."""
    hill, share = Area("Made up hill", -118.59, 34.09, "test"), [1.0]
    epsg, west, _, _, north = bounds(hill)
    monkeypatch.setattr(fetch, "PHOTOS", tmp_path)
    monkeypatch.setattr(fetch, "photo_files", lambda area, year: [dict(id="one", date="2022-05-01")])
    monkeypatch.setattr(fetch, "read_part", lambda f, x0, y1, shape: (
        np.full((shape[0], round(shape[1] * share[0])), 9, np.uint8), Affine(PX, 0, x0, 0, -PX, y1)))
    (tmp_path / "made-up-hill_grid.json").write_text(json.dumps([epsg, west, north]))
    return hill, share


def test_an_incomplete_photo_is_not_saved(hill, tmp_path):
    hill, share = hill
    share[0] = 0.25
    with pytest.raises(Unusable, match="2022 photos cover only 25.0% of Made up hill"):
        load_area(hill, 2022)
    assert [p.name for p in tmp_path.iterdir()] == ["made-up-hill_grid.json"]
    share[0] = 1.0
    assert (load_area(hill, 2022) == 9).all() and (load_area(hill, 2022) == 9).all()
    assert not list(tmp_path.glob("*.part"))


def test_a_damaged_photo_is_named(hill, tmp_path):
    hill, _ = hill
    load_area(hill, 2022)
    path = tmp_path / "made-up-hill_2022.npy"
    for left in (path.read_bytes()[:1000], b""):
        path.write_bytes(left)
        with pytest.raises(Unusable, match="made-up-hill_2022.npy is damaged. Delete it"):
            load_area(hill, 2022)


def test_a_save_that_breaks_off_leaves_nothing(tmp_path, monkeypatch):
    def breaks_off(out, data):
        out.write(b"half")
        raise KeyboardInterrupt

    save(tmp_path / "old.npy", np.arange(3))
    monkeypatch.setattr(np, "save", breaks_off)
    for name in ("old.npy", "new.npy"):
        with pytest.raises(KeyboardInterrupt):
            save(tmp_path / name, np.arange(5))
    assert [p.name for p in tmp_path.iterdir()] == ["old.npy"]
    np.testing.assert_array_equal(np.load(tmp_path / "old.npy"), np.arange(3))


def test_a_hill_without_photos_to_line_up_with_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "PHOTOS", tmp_path)
    monkeypatch.setattr(fetch, "photo_files", lambda area, year: [])
    with pytest.raises(Unusable, match="no 2022 photos of Made up hill"):
        area_grid(Area("Made up hill", -118.59, 34.09, "test"))
    assert not list(tmp_path.iterdir())
