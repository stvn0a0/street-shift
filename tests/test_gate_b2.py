import numpy as np
import pytest

from eval.gate_b2 import gate_b2, interval, judge_hill, line, load, save, usual_scale
from streetshift.bars import Answers
from streetshift.dataset import plane_at
from streetshift.fetch import PX
from streetshift.nearby import TwoWay, split_ground
from tests.tables import made_up
from tests.test_nearby import ground


def hill(right, n=1000, answered=None, name="a"):
    """A hill where the first `right` of its answers are inside their bars."""
    t = made_up(n, area=name)
    t.error_m[:] = 0
    t.error_m[right:] = 5
    ok = np.arange(n) < (n if answered is None else answered)
    return t, Answers(np.ones((n, 2)), ok)


def judge(*hills, needed=0):
    return gate_b2([t for t, _ in hills], [a for _, a in hills], needed)


@pytest.mark.parametrize("right, passed", [(850, True), (950, True), (849, False), (951, False)])
def test_line_is_exact(right, passed):
    assert judge(hill(right), needed=1).passed is passed


def test_hills_count_the_same():
    r = judge(hill(90, 100, name="small"), hill(8000, 10_000, name="large"))
    assert r.inside == pytest.approx(0.85) and r.passed


def test_too_many_bad_hills_fails():
    good, bad = [hill(950, name=f"g{i}") for i in range(3)], hill(799, name="bad")
    assert judge(*good, bad, needed=3).passed and not judge(*good, bad, needed=4).passed


def test_exactly_80_is_enough_for_one_hill():
    assert judge(hill(800, name="a"), hill(950, name="b"), needed=2).passed


def test_refused_hill_counts_against():
    refused = hill(1000, answered=0, name="refused")
    r = judge(hill(900, name="a"), hill(900, name="b"), refused, needed=2)
    assert r.inside == pytest.approx(0.9) and r.share_answered == pytest.approx(2 / 3) and r.hills_ok == 2 and r.passed
    assert not judge(hill(900, name="a"), refused, needed=2).passed


def test_too_few_answers_fails():
    assert judge(hill(360, answered=400), needed=1).passed
    assert not judge(hill(360, answered=399), needed=1).passed


def test_nothing_answered_is_not_a_pass():
    assert not judge(hill(0, answered=0), needed=0).passed


def test_usual_scale_keeps_the_promise_on_a_hill_it_has_not_seen():
    hills = [ground(i, (0.2, 0.2), versions=2) for i in range(3)]
    scale, rule = usual_scale(hills)
    error, bars = np.abs(ground(7, (0.2, 0.2)).error_m), rule.bars(ground(7)) * scale
    assert (error <= bars).all(1).mean() == pytest.approx(0.9, abs=0.02)


def test_saved_rule_gives_the_same_bars(tmp_path):
    t = ground(versions=2)
    scale, rule = usual_scale([ground(i, versions=2) for i in range(2)])
    save(tmp_path / "rule.json", rule, scale)
    again, usual = load(tmp_path / "rule.json")
    assert usual == scale
    np.testing.assert_array_equal(again.bars(t), rule.bars(t))


def test_judged_square_uses_ring_bars_and_only_the_middle():
    t = ground(spread=(0.45, 0.45))
    _, rule = usual_scale([ground(i, (0.15, 0.15), versions=2) for i in range(2)])
    j = judge_hill(t, rule, 1.0)
    assert j.scale > 2 and len(j.table) == split_ground(t)[0].sum()
    assert j.answers.answered.any()


def test_judged_square_is_refused_without_still_ground():
    t = ground()
    t.ratio[split_ground(t)[1]] = 0
    j = judge_hill(t, TwoWay().fit([ground(1)]), 1.0)
    assert j.scale is None and not j.answers.answered.any() and "too little" in j.reason


def tilted(shift_middle=0.0):
    t = ground(spread=(0.1, 0.1))
    t.error_m[:] += plane_at(np.array([[2.0, 0], [1.5, 0], [0, 0.0]]), t.x, t.y) * PX
    t.error_m[split_ground(t)[0]] += [shift_middle, 0]
    return t


def test_judging_takes_the_tilt_out_of_the_middle():
    j = judge_hill(tilted(), TwoWay().fit([ground(1, (0.1, 0.1))]), 3.0)
    assert np.abs(np.median(j.table.error_m, axis=0)).max() < 0.02


def test_judging_never_uses_the_middle_to_find_the_tilt():
    """If the middle really moved, all of that move must stay in it."""
    rule = TwoWay().fit([ground(1, (0.1, 0.1))])
    still, moved = judge_hill(tilted(), rule, 3.0), judge_hill(tilted(3.0), rule, 3.0)
    np.testing.assert_allclose(moved.table.error_m - still.table.error_m, np.tile([3.0, 0.0], (len(still.table), 1)), atol=1e-9)
    assert moved.scale == still.scale


def test_answers_use_the_width_found_on_the_ring():
    rule = TwoWay().fit([ground(1, (0.15, 0.15))])
    j = judge_hill(ground(spread=(0.45, 0.45)), rule, 1.0)
    np.testing.assert_allclose(j.answers.bars, rule.bars(j.table) * j.scale)


def test_usual_width_comes_from_hills_the_rule_has_not_seen(monkeypatch):
    import eval.gate_b2 as g

    hills, seen = [ground(i, versions=1) for i in range(3)], []

    class Spy(TwoWay):
        def fit(self, tables):
            self.learned = [id(t) for t in tables]
            return super().fit(tables)

    monkeypatch.setattr(g, "TwoWay", Spy)
    real = g.shares
    monkeypatch.setattr(g, "shares", lambda t, rule: seen.append(id(t) in rule.learned) or real(t, rule))
    g.usual_scale(hills)
    assert seen == [False] * 3


def test_every_hill_refused_is_reported_not_a_crash():
    r = judge(hill(0, answered=0), needed=1)
    assert interval(list(r.by_area.values())) == (pytest.approx(float("nan"), nan_ok=True),) * 2 and "refused" in line("x", r)
