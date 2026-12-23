import numpy as np
import pytest

from eval.gate_b import gate_b
from streetshift.bars import Answers
from tests.tables import made_up

AREAS = "abcd"


def case(shares, answered=True):
    """Four areas of 1,000 matches, each with this share inside its bars."""
    tables, answers = [], []
    for name, share in zip(AREAS, shares):
        t = made_up(1000, area=name)
        t.error_m[:] = np.where(np.arange(1000) < round(share * 1000), 0.1, 5.0)[:, None]
        tables.append(t)
        answers.append(Answers(np.ones((1000, 2)), np.full(1000, answered)))
    return gate_b(tables, answers)


@pytest.mark.parametrize("share, passed", [(0.85, True), (0.95, True), (0.849, False), (0.951, False)])
def test_line_is_exact(share, passed):
    r = case([share] * 4)
    assert r.passed is passed and r.inside == pytest.approx(share)


def test_one_bad_area_fails():
    assert case([0.95, 0.95, 0.95, 0.80]).passed
    r = case([0.95, 0.95, 0.95, 0.799])
    assert not r.passed and r.by_area["d"] == pytest.approx(0.799)


def test_no_answers_is_not_a_pass():
    r = case([0.9] * 4, answered=False)
    assert not r.passed and r.share_answered == 0


def test_an_area_without_answers_is_not_a_pass():
    tables = [made_up(1000, area=n) for n in AREAS]
    answers = [Answers(np.ones((1000, 2)) * 1.2, np.full(1000, n != "d")) for n in AREAS]
    assert not gate_b(tables, answers).passed


def test_neighbors_must_be_clearly_ahead_to_be_picked():
    from eval.set_bars import pick

    assert pick({"logistic": 0.50, "neighbors": 0.51}) == "logistic"
    assert pick({"logistic": 0.50, "neighbors": 0.52}) == "neighbors"
    assert pick({"logistic": 0.50}) == "logistic" and pick({"neighbors": 0.30}) == "neighbors"


def test_versions_are_told_apart():
    from eval.gate_b import versions

    t = made_up(6)
    t.y[:] = [10, 20, 30, 10, 20, 10]
    assert versions(t).tolist() == [0, 0, 0, 1, 1, 2]
