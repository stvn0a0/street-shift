import numpy as np
import torch

from streetshift import dataset
from streetshift.areas import AREAS
from streetshift.dataset import build, fit_plane, grid_points, measure, plane_at
from streetshift.pairs import Added, warp
from tests.test_match import ground

NO_PLANE = np.zeros((3, 2))


def pair(img, east, south, b=None):
    moved = warp(img, lambda x, y: (torch.full_like(x, east), torch.full_like(y, south))) if b is None else b
    return Added(img, moved, "b", lambda xs, ys: np.tile([float(east), float(south)], (len(xs), 1)))


def table(img, p, ok=None):
    ok = np.ones(img.shape, bool) if ok is None else ok
    return measure(p, ok, NO_PLANE, "Test hill")


def test_error_is_measured_minus_true():
    img = ground(900)
    t = table(img, pair(img, 2, -3))
    assert np.median(np.hypot(*t.error_m.T)) < 0.05
    wrong = pair(img, 2, -3)
    wrong.true_shift = lambda xs, ys: np.tile([0.0, -3.0], (len(xs), 1))
    assert abs(np.median(table(img, wrong).error_m[:, 0]) - 1.2) < 0.05  # 2 pixels too far east


def test_back_match_flags_bad():
    img = ground(900)
    p = pair(img, 2, -3)
    p.b[:450] = np.random.default_rng(0).uniform(1, 255, (450, 900))
    t = table(img, p)
    assert np.median(t.back_px[t.y < 350]) > 3
    assert np.median(t.back_px[t.y > 550]) < 0.2


def test_neighbors_flag_the_odd_one_out():
    img = ground(900)
    p = pair(img, 2, -3)
    cx = cy = 88 + 5 * 64  # well inside, and small enough to leave the neighbors alone
    spot = slice(cy - 45, cy + 45), slice(cx - 45, cx + 45)
    p.b[spot] = warp(img, lambda X, Y: (torch.full_like(X, -9), torch.full_like(Y, 9)))[spot]
    t = table(img, p)
    here = (t.x == cx) & (t.y == cy)
    assert t.neighbor_px[here][0] > 8
    assert np.median(t.neighbor_px) < 0.2


def test_edge_patches_finite():
    img = ground(900)
    p = pair(img, 2, -3)
    p.b[:300, :300] = 0
    t = table(img, p)
    for name in ("shift", "error_m", "ratio", "back_px", "neighbor_px", "score_map"):
        assert np.isfinite(getattr(t, name)).all(), name


def test_too_few_neighbors_counts_as_disagreement():
    img = ground(200)  # room for one patch only
    t = table(img, pair(img, 0, 0))
    assert len(t.x) == 1 and t.neighbor_px[0] == 20


def test_only_still_ground():
    img = ground(900)
    ok = np.ones(img.shape, bool)
    ok[:, :450] = False
    assert (table(img, pair(img, 2, -3), ok).x >= 450).all()


def test_lost_patches_are_dropped():
    img = ground(900)
    p = pair(img, 2, -3)
    p.true_shift = lambda xs, ys: np.where(np.asarray(xs)[:, None] < 450, np.nan, [[2.0, -3.0]])
    t = table(img, p)
    assert (t.x >= 450).all() and len(t.patch_a) == len(t.x)


def test_patch_b_is_moved_back():
    img = ground(900)
    t = table(img, pair(img, 5, -7))
    good = np.abs(t.patch_a.astype(float) - t.patch_b).mean()
    assert good < 1  # a whole-pixel move lines up again


def test_plane_is_removed():
    x, y = grid_points((3000, 3000))
    true = np.array([[0.5, -0.2], [1.0, 0.0], [0.0, -2.0]])
    shift = plane_at(true, x, y)
    shift[::10] += 15  # some bad matches must not matter
    np.testing.assert_allclose(fit_plane(x, y, shift), true, atol=0.02)


def test_around_holds_neighbor_moves_relative_to_the_patch():
    from streetshift.dataset import around_field

    rows, cols = 15, 20
    shift = np.zeros((rows * cols, 2))
    shift[7 * cols + 10] = [3.0, -1.0]
    f = around_field(shift, np.full(rows * cols, 2.0), rows, cols, np.array([7 * cols + 9, 0]))
    assert f.shape == (2, 13, 13, 4)
    np.testing.assert_allclose(f[0, 6, 7, :2], [3, -1])  # the odd one is one step east
    np.testing.assert_allclose(f[0, 6, 6], [0, 0, np.log(2), 1], atol=1e-3)
    assert (f[1, :6, :, 3] == 0).all() and (f[1, 6:, 6:, 3] == 1).all()  # nothing north of the first row


def test_wide_signs_see_a_stretched_neighborhood():
    from streetshift.dataset import wide_signs

    f = np.zeros((2, 13, 13, 4), np.float32)
    f[..., 3] = 1
    f[1, ..., 0] = 4.0  # everything further out moved 4 pixels more
    f[1, 5:8, 5:8, 0] = 0  # but the nearest neighbors agree
    calm, stretched = wide_signs(f)
    assert stretched[2] > 3.5 and calm[2] == 0


def test_tables_made_differently_are_kept_apart(tmp_path, monkeypatch):
    """With 8 versions, a share of 0.060 deforms none of them and 0.065 deforms one."""
    img, made = ground(300), []
    monkeypatch.setattr(dataset, "TABLES", tmp_path)
    monkeypatch.setattr(dataset, "load_area", lambda area, year: img)
    monkeypatch.setattr(dataset, "still_ground", lambda area: np.ones(img.shape, bool))
    monkeypatch.setattr(dataset, "add_shift", lambda a, b, key, deform, slide: made.append((bool(deform), bool(slide))) or pair(img, 1, 0))

    def kinds(deform_share, slide_share):
        made.clear()
        build(AREAS[0], (2022, 2024), 8, deform_share, 1, slide_share)
        return tuple(np.sum(made, 0)) if made else "kept"

    assert [kinds(0.060, 0), kinds(0.065, 0), kinds(0, 0.065)] == [(0, 0), (1, 0), (0, 1)]
    assert [kinds(0.050, 0), kinds(0.065, 0), kinds(0, 0.065)] == ["kept"] * 3
    assert kinds(0.5, 0.5) == (4, 4) and (tmp_path / "topanga_2022-2024_v8_d50_l50_s1" / "done.json").exists()  # as already saved
