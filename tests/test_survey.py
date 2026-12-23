import datetime as dt
import json
import subprocess

import numpy as np
import pytest
from pyproj import Transformer

from streetshift import survey
from streetshift.survey import DATES, NotAllowed, allow_sealed, markers

FOOT = 1200 / 3937
TO_FEET = Transformer.from_crs(26911, 2229, always_xy=True)


def write(path, places, east_per_step=0.0, north_per_step=0.0, extra=None):
    """A made-up survey: each marker moves by the same amount in meters between surveys. Stored as (north, east) in feet."""
    out = {}
    for k, day in enumerate(DATES):
        e, n = TO_FEET.transform(places[:, 0] + k * east_per_step, places[:, 1] + k * north_per_step)
        out[day] = [list(map(float, p)) for p in np.stack([n, e], 1)]
        if extra is not None:
            out[day] += extra(k)
    path.write_text(json.dumps(out))
    return path


# 400 m cells: the first two have an even index sum, the last two an odd one
EVEN = np.array([[372200.0, 3736200.0], [373000.0, 3736200.0]])
ODD = EVEN + [400, 0]


def cells(m):
    return ((m.x * 0.6 + 371000) // 400 + (3738200 - m.y * 0.6) // 400) % 2


def test_feet_and_directions(tmp_path):
    p = write(tmp_path / "s.json", EVEN, east_per_step=0.1, north_per_step=-0.5)
    m = markers("opened", p)
    assert len(m.x) == 2
    # Between May 11 2022 and May 6 2024: from 225/377 of the way through step 1, to 19/41 of the way through step 6
    steps = (5 + 19 / 41) - 225 / 377
    np.testing.assert_allclose(m.moved_m, [[0.1 * steps, 0.5 * steps]] * 2, atol=0.02)
    np.testing.assert_allclose(371000 + m.x * 0.6, EVEN[:, 0] + 0.1 * 225 / 377, atol=0.05)


def test_sealed_never_reach_the_caller(tmp_path):
    p = write(tmp_path / "s.json", np.concatenate([EVEN, ODD]), north_per_step=-0.5)
    m = markers("opened", p)
    assert len(m.x) == 2 and (cells(m) == 0).all()
    with pytest.raises(NotAllowed) as problem:
        markers("sealed", p, tmp_path)  # a folder with no tag
    said = str(problem.value)
    assert not any(c.isdigit() for c in said)


def test_opened_answer_is_the_same_whatever_the_sealed_ones_did(tmp_path):
    a = markers("opened", write(tmp_path / "a.json", np.concatenate([EVEN, ODD]), north_per_step=-0.5))
    b = markers("opened", write(tmp_path / "b.json", EVEN, north_per_step=-0.5))
    np.testing.assert_array_equal(a.moved_m, b.moved_m)


def test_ambiguous_links_are_dropped(tmp_path):
    """Two markers a meter apart that both move can't be told apart, so neither is used."""
    twins = np.array([[372200.0, 3736200.0], [372201.0, 3736200.0], [373000.0, 3736200.0]])
    m = markers("opened", write(tmp_path / "s.json", twins, east_per_step=0.6))
    assert len(m.x) == 1


def test_broken_file_error_says_nothing_about_places(tmp_path):
    p = write(tmp_path / "s.json", np.concatenate([EVEN, ODD]))
    held = json.loads(p.read_text())
    held[DATES[2]][3] = [1861234.5, "oops 6441234.5"]
    p.write_text(json.dumps(held))
    with pytest.raises(ValueError) as problem:
        markers("opened", p)
    assert "6441" not in str(problem.value) and "1861" not in str(problem.value)
    assert problem.value.__suppress_context__


@pytest.fixture
def repo(tmp_path):
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    run("init", "-q")
    run("config", "user.email", "a@example.com")
    run("config", "user.name", "a")
    (tmp_path / "code.py").write_text("1")
    run("add", "-A")
    run("commit", "-qm", "one")
    return tmp_path, run


def test_sealed_needs_the_tag(repo):
    path, run = repo
    with pytest.raises(NotAllowed, match="tag"):
        allow_sealed(path)
    run("tag", "gate-c-frozen")
    assert len(allow_sealed(path)) == 40
    (path / "code.py").write_text("2")
    with pytest.raises(NotAllowed, match="not committed"):
        allow_sealed(path)
    run("commit", "-qam", "two")
    with pytest.raises(NotAllowed, match="tag"):
        allow_sealed(path)


def test_opening_marks_the_seal_and_gives_only_odd_cells(repo):
    path, run = repo
    p = write(path / "s.json", np.concatenate([EVEN, ODD]), north_per_step=-0.5)
    run("tag", "gate-c-frozen")
    m = markers("sealed", p, path)
    assert len(m.x) == 2 and (cells(m) == 1).all()
    seal = json.loads((path / survey.SEAL).read_text())
    assert seal["commit"] == allow_sealed(path)


def test_a_crash_can_be_finished_only_on_the_same_commit(repo):
    path, run = repo
    p = write(path / "s.json", ODD, north_per_step=-0.5)
    run("tag", "gate-c-frozen")
    markers("sealed", p, path)
    markers("sealed", p, path)  # no result was saved, so the same run may be finished
    (path / "code.py").write_text("3")
    run("commit", "-qam", "changed")
    run("tag", "-f", "gate-c-frozen")
    with pytest.raises(NotAllowed, match="other commit"):
        markers("sealed", p, path)


def test_a_second_result_is_refused(repo):
    path, run = repo
    run("tag", "gate-c-frozen")
    allow_sealed(path)
    (path / survey.RESULT).parent.mkdir()
    (path / survey.RESULT).write_text("{}")
    with pytest.raises(NotAllowed, match="already"):
        allow_sealed(path)


def test_seal_is_marked_before_reading(repo):
    path, run = repo
    (path / "s.json").write_text("broken")
    run("tag", "gate-c-frozen")
    with pytest.raises(ValueError):
        markers("sealed", path / "s.json", path)
    assert (path / survey.SEAL).exists()


def feet(places):
    e, n = TO_FEET.transform(places[:, 0], places[:, 1])
    return [list(map(float, p)) for p in np.stack([n, e], 1)]


def edited(path, change):
    held = json.loads(path.read_text())
    change(held)
    path.write_text(json.dumps(held))
    return path


def test_a_long_gap_around_a_photo_day_drops_the_marker(tmp_path):
    """Without the April 2024 survey, the two around the 2024 photo are 81 days apart, and 60 is the most allowed."""
    p = edited(write(tmp_path / "a.json", EVEN), lambda h: h[DATES[5]].pop(0))
    assert len(markers("opened", p).x) == 1
    p = edited(write(tmp_path / "b.json", EVEN), lambda h: h[DATES[1]].pop(0))  # 742 days around the 2022 photo
    assert len(markers("opened", p).x) == 1


def test_far_jumps_are_not_linked(tmp_path):
    """4 m between two surveys is too far; just under is fine."""
    for step, found in ((3.9, 2), (4.1, 0)):
        p = write(tmp_path / f"{step}.json", EVEN)
        moved = {d: feet(EVEN + [0, -step * (k >= 5)]) for k, d in enumerate(DATES)}
        assert len(markers("opened", edited(p, lambda h: h.update({d: moved[d] for d in DATES[:6]} | {DATES[6]: moved[DATES[5]]}))).x) == found


def test_every_cell_is_sorted_by_both_its_indices(tmp_path):
    grid = np.array([[372200.0 + 400 * i, 3736200.0 - 400 * j] for i in range(4) for j in range(4)])
    m = markers("opened", write(tmp_path / "s.json", grid))
    assert len(m.x) == 8 and (cells(m) == 0).all() and len(set(m.cell)) == 8
    np.testing.assert_allclose(sorted(3738200 - m.y * 0.6), sorted(g[1] for g in grid if (g[0] // 400 + g[1] // 400) % 2 == 0), atol=0.01)


def test_markers_at_the_edge_of_the_photo_are_left_out(tmp_path):
    west = np.array([[371000 + 69 * 0.6, 3736200.0 - 400], [371000 + 71 * 0.6, 3736200.0 - 800 + 400 + 300], [372200.0, 3736200.0]])
    m = markers("opened", write(tmp_path / "s.json", west))
    assert m.x.min() > 70
