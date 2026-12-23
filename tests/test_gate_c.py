import json

import numpy as np
import pytest

from eval import gate_c as g
from streetshift.slide import Each


def case(n=16, answered=12, right=12, error=0.5, bar=0.9, still_too=0):
    """n markers that moved 4 m south, plus some that hardly moved. The first `right` answers are `error` off, the rest 2 m."""
    total = n + still_too
    truth = np.tile([0.0, 4.0], (total, 1))
    truth[n:] = 0.2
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


def test_seal_is_marked_broken_before_the_markers_are_read(tmp_path, monkeypatch):
    """If the run dies halfway, it still counts as the one run."""
    seal, order = tmp_path / "runs/seal.json", []
    monkeypatch.setattr(g, "OPENED_THE_SEAL", str(seal))
    monkeypatch.setattr(g, "allow_sealed", lambda: order.append("asked") or "abc")
    monkeypatch.setattr(g, "measure", lambda: order.append("measured") or None)

    def read(which):
        assert which == "sealed" and json.loads(seal.read_text())["commit"] == "abc"
        raise RuntimeError("stop here")

    monkeypatch.setattr(g, "markers", read)
    with pytest.raises(RuntimeError, match="stop here"):
        g.main("sealed")
    assert order == ["asked", "measured"]
