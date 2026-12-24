import json
import subprocess

import numpy as np
import pytest
from affine import Affine

from eval import gate_d
from streetshift.quake import Jump, Width

NORTH_WEST_LINE = np.array([0.85, 0.53])  # across, from the west side to the east side


def test_middle_of_a_square():
    img = np.full((200, 200), 1.0, np.float32)
    img[:, 100:] = 3.0
    img[:60, :60] = np.nan
    img[150:, 150:] = 5000  # a wild value counts as empty
    at = Affine(2, 0, 1000, 0, -2, 9000)
    xy = np.array([[1100 + 40, 8800], [1300, 8800], [1040, 8960], [1390, 8610], [5000, 5000]])
    got = gate_d.middles(img, at, None, xy)
    assert got[0] == 1.0 and got[1] == 3.0 and np.isnan(got[2:]).all()


def test_nodata_is_empty():
    img = np.full((100, 100), -9.0, np.float32)
    assert np.isnan(gate_d.middles(img, Affine(2, 0, 0, 0, -2, 200), -9.0, np.array([[100, 100]]))).all()


def test_zero_is_empty_and_wild_is_measured_from_the_maps_own_middle():
    at, xy = Affine(2, 0, 0, 0, -2, 200), np.array([[100, 100]])
    assert np.isnan(gate_d.middles(np.zeros((100, 100), np.float32), at, None, xy)).all()
    assert gate_d.middles(np.full((100, 100), 12.5, np.float32), at, None, xy)[0] == 12.5  # an overall offset cancels in a jump


def test_empty_map_gives_no_signs_and_no_crash():
    raw, scale, signs = gate_d.settle(np.full((5, 2), np.nan), NORTH_WEST_LINE, np.full(5, 2.4))
    assert np.isnan(raw).all() and scale == 1.0 and signs == [1, 1]


def test_our_own_jumps_must_go_west_and_north():
    ways, yes = (True, True), np.ones((3, 2), bool)
    jump = lambda e, s: Jump(np.tile([e, s], (3, 1)), np.full((3, 2), 0.5), yes)
    assert gate_d.right_way(jump(-1.0, -2.0), ways)
    assert not gate_d.right_way(jump(-1.0, 2.0), ways) and not gate_d.right_way(jump(1.0, -2.0), ways)
    assert gate_d.right_way(jump(1.0, -2.0), (False, True))  # a direction that gives no answers doesn't count


def test_sign_and_units_come_from_geology_and_field_slips():
    right_lateral = np.tile([-1.5, -2.0], (30, 1))  # the west side goes west and north, in our east and south
    field = np.full(30, 2.4)
    for wrong in ([1, 1], [-1, 1], [1, -1]):
        np.testing.assert_allclose(gate_d.settle(right_lateral * wrong, NORTH_WEST_LINE, field)[0], right_lateral)
    np.testing.assert_allclose(gate_d.settle(right_lateral * 100, NORTH_WEST_LINE, field)[0], right_lateral)


def test_score_counts_each_direction_by_itself():
    jump = Jump(np.array([[1.0, 0], [2.0, 0], [3.0, 0], [9.0, 9]]), np.full((4, 2), 0.5), np.array([[1, 0], [1, 1], [1, 1], [1, 1]], bool))
    truth = np.array([[1.2, 0.0], [2.9, 0.1], [np.nan, 1.0], [9.0, 9.0]])
    east, south = gate_d.score(jump, (True, True), truth)
    assert (east.places, east.answered, east.no_map, east.right) == (4, 4, 1, 2)
    assert east.middle_error == pytest.approx(0.2)
    assert east.still_right == 0 and east.still_error == pytest.approx(2.9)
    assert (south.answered, south.right) == (3, 2)
    assert gate_d.score(jump, (False, True), truth)[0].answered == 0


def test_go_on_needs_all_three():
    fine = Width(3.2, (True, True), (0.95, 0.93), (300, 250))
    some = np.array([[1, 0], [0, 1], [0, 0]], bool)
    assert gate_d.go_on(fine, some)
    assert not gate_d.go_on(fine, np.array([[1, 0], [0, 0], [0, 0]], bool))
    assert not gate_d.go_on(Width(None, (True, True), (0.8, 0.8), (300, 250)), some)
    assert not gate_d.go_on(Width(3.2, (False, False), (0.9, 0.9), (20, 30)), some)


@pytest.fixture
def repo(tmp_path):
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    git("init", "-q")
    path = tmp_path / gate_d.ANSWERS
    path.parent.mkdir(parents=True)
    path.write_text("{}")
    git("add", "."), git("commit", "-qm", "answers"), git("tag", gate_d.TAG)
    return tmp_path, git


def test_score_opens_only_on_the_tagged_answers(repo):
    root, git = repo
    gate_d.allow_score(root)
    (root / gate_d.ANSWERS).write_text('{"changed": 1}')
    with pytest.raises(gate_d.NotAllowed, match="not committed"):
        gate_d.allow_score(root)
    git("commit", "-qam", "changed")
    with pytest.raises(gate_d.NotAllowed, match="tag"):
        gate_d.allow_score(root)


def test_score_needs_answers_and_runs_once(repo):
    root, git = repo
    (root / gate_d.RESULT).write_text("done")
    with pytest.raises(gate_d.NotAllowed, match="already"):
        gate_d.allow_score(root)
    (root / gate_d.RESULT).unlink()
    git("rm", "-q", gate_d.ANSWERS), git("commit", "-qm", "gone"), git("tag", "-f", gate_d.TAG)
    with pytest.raises(gate_d.NotAllowed, match="no saved answers"):
        gate_d.allow_score(root)


def test_answers_must_be_inside_the_tagged_commit(repo):
    root, git = repo
    git("rm", "-q", "--cached", gate_d.ANSWERS), git("commit", "-qm", "forgot the answers"), git("tag", "-f", gate_d.TAG)
    with pytest.raises(gate_d.NotAllowed, match="not in the tagged commit"):
        gate_d.allow_score(root)


SOUTH_UP, LON_LAT = Affine(10, 0, 0, 0, 10, 0), Affine(1e-4, 0, -117.6, 0, -1e-4, 35.85)


@pytest.fixture
def rehearsal(repo, monkeypatch):
    """The whole scoring step on a made-up map: the west side went 0.8 m west and 1.2 m north, the east side the opposite."""
    import rasterio

    root, git = repo
    box = np.array(gate_d.bounds(gate_d.AREA)[1:], float)
    center, across = (box[:2] + box[2:]) / 2, NORTH_WEST_LINE / np.hypot(*NORTH_WEST_LINE)
    xy = center + np.arange(-10, 10)[:, None] * 200 * np.array([-across[1], across[0]])
    n = len(xy)
    answers = dict(width=3.2, ways=[True, True], across=across.tolist(), xy=xy.tolist(), moved=[[-1.6, -2.4]] * n, bars=[[0.5, 0.5]] * n,
                   usable=[[True, True]] * n, split=[True] * 5 + [False] * (n - 5))
    (root / gate_d.ANSWERS).write_text(json.dumps(answers))
    git("add", "."), git("commit", "-qm", "answers"), git("tag", "-f", gate_d.TAG)
    monkeypatch.chdir(root)
    monkeypatch.setattr(gate_d, "field_slips", lambda box: np.full((20, 3), 2.6))
    monkeypatch.setattr(gate_d, "MAPS", {way: root / f"{way}.tif" for way in ("EW", "NS")})
    at = Affine(10, 0, box[0] - 500, 0, -10, box[3] + 500)
    rows, cols = int((box[3] - box[1] + 1000) / 10), int((box[2] - box[0] + 1000) / 10)
    c, r = np.meshgrid(np.arange(cols) + 0.5, np.arange(rows) + 0.5)
    x, y = at @ (c, r)
    side = np.where((x - center[0]) * across[0] + (y - center[1]) * across[1] < 0, 1.0, -1.0)

    def run(change=lambda img: img, at=at, crs=32611, tags=None):
        for way, img in (("EW", -0.8 * side), ("NS", 1.2 * side)):
            img = change(img).astype(np.float32)
            with rasterio.open(gate_d.MAPS[way], "w", driver="GTiff", height=rows, width=cols, count=1, dtype="float32", crs=crs, transform=at) as f:
                f.write(img, 1)
                if tags:
                    f.scales = tags
        gate_d.main("score")
        return (root / gate_d.RESULT).read_text()

    return run, root


@pytest.mark.parametrize("change", [lambda v: v, lambda v: v * 100, lambda v: -v, lambda v: v + 12])
def test_scoring_from_end_to_end(rehearsal, change):
    run, root = rehearsal
    said = run(change)
    assert said.count("inside the bar 20 of 20") == 2 and said.count("inside the bar 0 of 20") == 2
    assert "simple places 15 of 15 | split places 5 of 5" in said
    np.testing.assert_allclose(json.loads((root / gate_d.THEIRS).read_text()), [[-1.6, -2.4]] * 20, atol=0.01)


def test_a_map_that_names_no_system_is_read_as_utm_11(rehearsal):
    assert rehearsal[0](crs=None).count("inside the bar 20 of 20") == 2


def test_an_empty_map_is_written_up_not_a_crash(rehearsal):
    assert "inside the bar 0 of 0" in rehearsal[0](lambda v: v * 0)


@pytest.mark.parametrize("odd", [dict(at=SOUTH_UP), dict(at=LON_LAT, crs=4326), dict(crs=None, at=Affine(10, 0, 0, 0, -10, 10000)), dict(tags=(0.01,))])
def test_an_odd_map_is_refused_before_it_is_read(rehearsal, odd):
    run, root = rehearsal
    with pytest.raises(gate_d.NotAllowed, match="map"):
        run(**odd)
    assert not (root / gate_d.RESULT).exists() and not (root / gate_d.THEIRS).exists()
