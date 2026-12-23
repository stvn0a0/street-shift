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
