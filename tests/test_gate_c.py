import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from eval import gate_c as g
from shapely.geometry import box

from streetshift import survey
from streetshift.layout import Layout
from streetshift.pairs import warp
from streetshift.slide import Each
from tests.test_match import ground
from tests.test_survey import write


def case(n=16, answered=12, right=12, error=0.5, bar=0.9, still_too=0):
    """n markers that moved 4 m south, plus some that hardly moved. The first `right` answers are `error` off, the rest 2 m."""
    total = n + still_too
    truth = np.tile([0.0, 4.0], (total, 1))
    truth[n:] = [0.0, 0.99]
    off = np.where(np.arange(total) < right, error, 2.0)
    ok = np.arange(total) < answered
    return truth, Each(truth + np.stack([np.zeros(total), off], 1), np.full((total, 2), bar), np.stack([ok, ok], 1), 3.2)


@pytest.mark.parametrize("kw, verdict", [
    (dict(answered=10, right=8), "PASS"),
    (dict(answered=10, right=7), "MISS"),
    (dict(answered=9, right=9), "TOO FEW TO JUDGE"),
    (dict(n=20, answered=10, right=10), "PASS"),
    (dict(n=21, answered=10, right=10), "TOO FEW TO JUDGE"),  # 10 answers, but under half
    (dict(answered=12, right=12, error=1.0, bar=1.2), "PASS"),
    (dict(answered=12, right=12, error=1.001, bar=1.2), "MISS"),
])
def test_lines_are_exact(kw, verdict):
    assert g.score(*case(**kw)).verdict == verdict


def test_markers_that_hardly_moved_do_not_count():
    r = g.score(*case(answered=16, right=16, still_too=5))
    assert r.moving == 16 and r.answered == 16


def test_direction_of_the_error_does_not_matter():
    truth, each = case(answered=12, right=12)
    each.moved_m[:, 1] = 2 * truth[:, 1] - each.moved_m[:, 1]
    assert g.score(truth, each).verdict == "PASS" and g.score(truth, each).middle_error == pytest.approx(0.5)


def test_east_west_never_changes_the_verdict():
    truth, each = case()
    each.moved_m[:, 0] = 99
    assert g.score(truth, each).verdict == "PASS"


def test_nothing_answered_is_not_a_pass():
    assert g.score(*case(answered=0, right=0)).verdict == "TOO FEW TO JUDGE"


@pytest.mark.parametrize("kw, stop", [(dict(answered=8, right=7), False), (dict(answered=7, right=7), True), (dict(answered=10, right=7), True)])
def test_rehearsal_stop_rule(kw, stop):
    assert g.should_stop(g.score(*case(**kw))) is stop


def one(truth, photo, bar=0.9, n=12):
    """n markers, all answered, all with the same movement and the same answer."""
    return g.score(np.tile(truth, (n, 1)), Each(np.tile(photo, (n, 1)).astype(float), np.full((n, 2), bar), np.ones((n, 2), bool), 3.2))


def test_eighty_percent_is_the_line():
    assert g.score(*case(answered=20, right=16, n=20)).verdict == "PASS"
    assert g.score(*case(answered=19, right=15, n=20)).verdict == "MISS"  # 78.9%


def test_moved_counts_both_directions_of_the_survey():
    assert one([0.9, 0.5], [0.9, 0.5]).moving == 12 and one([0.7, 0.7], [0.7, 0.7]).moving == 0


def test_still_markers_never_count():
    r = g.score(*case(n=16, still_too=5, answered=21, right=21))
    assert (r.moving, r.answered) == (16, 16)


def test_right_means_inside_the_bar_in_either_direction():
    assert one([0, 4], [0, 4.5], 0.5).right == 1 and one([0, 4], [0, 3.5], 0.5).right == 1
    assert one([0, 4], [0, 4.51], 0.5).right == 0 and one([0, 4], [0, 3.49], 0.5).right == 0


def test_middle_error_is_the_median():
    truth, each = case(n=12, answered=12, right=11, error=0.3)
    each.moved_m[11, 1] = 100
    assert g.score(truth, each).middle_error == pytest.approx(0.3)


SIZE, LOW, HIGH, EAST_END = 3000, 800, 2200, 1700  # taller than wide, so a mixed-up x and y shows


@pytest.fixture
def made_up(tmp_path, monkeypatch):
    """A whole made-up slide: ground that moved 1 m east and 4 m south, tilted photos, and a survey that agrees."""
    a = ground(SIZE)
    inside = lambda x, y: ((x > LOW) & (x < EAST_END) & (y > LOW) & (y < HIGH)) * 1.0
    b = warp(a, lambda x, y: (inside(x, y) / 0.6 + 3 * x / SIZE, inside(x, y) * 4 / 0.6 - 2 * y / SIZE))
    edge = lambda p: 371000 + p * 0.6
    north = lambda p: 3738200 - p * 0.6
    height = np.full((480, 560), 50.0)
    layout = Layout(box(edge(LOW), north(HIGH), edge(EAST_END), north(LOW)), box(0, 0, 1, 1), height)
    steps = (5 + 19 / 41) - 225 / 377
    spots = np.array([[edge(x), north(y)] for x in range(920, 1600, 110) for y in range(920, 2100, 170)])
    first = spots - np.array([1, -4]) * (225 / 377) / steps  # so that each is on its spot on the day of the first photo
    path = write(tmp_path / "survey.json", first, 1 / steps, -4 / steps)
    choice = Path("docs/results/bars-v2.json").resolve()
    run = lambda *args: subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)
    run("init", "-q")
    run("config", "user.email", "a@example.com")
    run("config", "user.name", "a")
    (tmp_path / ".gitignore").write_text("runs/\n")
    run("add", "-A")
    run("commit", "-qm", "one")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(g, "CHOICE", choice)
    monkeypatch.setattr(g, "photo", lambda year: {2022: a, 2024: b}[year])
    monkeypatch.setattr(g, "real_layout", lambda: layout)
    monkeypatch.setattr(survey, "SURVEY", path)
    monkeypatch.setattr(g, "INPUTS", (str(path),))
    return tmp_path, run, layout


def test_whole_sealed_run_on_a_made_up_slide(made_up, capsys):
    path, run, _ = made_up
    with pytest.raises(survey.NotAllowed):
        g.main("sealed")
    run("tag", "gate-c-frozen")
    r = g.main("sealed")
    assert r.verdict == "PASS" and r.right == 1 and r.middle_error < 0.15 and r.moving >= 20 and r.answered >= 0.8 * r.moving
    saved = json.loads((path / survey.RESULT).read_text())
    assert np.abs(np.median(saved["photo"], axis=0) - [1, 4]).max() < 0.1 and np.abs(np.array(saved["survey"]) - [1, 4]).max() < 0.05
    assert len(saved["inputs"]) == 1 and len(saved["commit"]) == 40
    out = capsys.readouterr().out
    assert "3737" not in out and "PASS" in out and "leftover" in out
    with pytest.raises(survey.NotAllowed, match="already"):
        g.main("sealed")


def test_readings_are_saved_before_anything_is_scored(made_up, monkeypatch):
    path, run, _ = made_up
    run("tag", "gate-c-frozen")
    with monkeypatch.context() as broken, pytest.raises(ZeroDivisionError):
        broken.setattr(g, "score", lambda *a, **k: 1 / 0)
        g.main("sealed")
    assert json.loads((path / survey.RESULT).read_text())["survey"]
    monkeypatch.setattr(g, "markers", None)
    assert g.main("again").verdict == "PASS"  # scores the saved answers, reads no marker


def test_opened_run_needs_no_tag_and_saves_nothing(made_up):
    path, _, _ = made_up
    assert g.main("opened").verdict == "PASS" and not (path / "runs").exists()


def test_markers_in_the_sea_get_no_answer(made_up, capsys):
    path, _, layout = made_up
    layout.height[:] = np.where(np.arange(480)[:, None] * 10 / 0.6 > 1500, 0.0, 50.0)
    in_sea = (survey.markers("opened").y > 1500).sum()
    g.main("opened")
    assert in_sea == 8 and f"{in_sea} with nothing to see" in capsys.readouterr().out


def test_few_answers_print_no_single_reading(capsys):
    truth, each = case(answered=2, right=2)
    g.say("x", g.score(truth, each))
    out = capsys.readouterr().out
    assert "2 of 2" not in out and "0.50" not in out and "under 3" in out
