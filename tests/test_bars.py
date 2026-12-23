import numpy as np
import pytest

from streetshift.bars import MAX_BAR_M, answer, coverage, find_scale, reasons
from tests.tables import made_up


class Known:
    """A rule that knows each match's true spread, times a mistake."""

    def __init__(self, times=1.0):
        self.times = times

    def bars(self, t):
        return t.wide_signs[:, :2] * self.times


def test_right_bars_need_no_scaling():
    assert find_scale(made_up(), Known()) == pytest.approx(1.0, abs=0.05)


def test_too_narrow_bars_are_widened():
    assert find_scale(made_up(), Known(0.5)) == pytest.approx(2.0, abs=0.1)


def test_scale_keeps_the_promise():
    t, rule = made_up(), Known(0.5)
    assert 0.90 <= coverage(t, answer(t, rule, find_scale(t, rule))) < 0.92


def test_refuses_wide_far_and_blank():
    t = made_up(4)
    t.wide_signs[:, :2] = 0.5
    t.wide_signs[0, 1] = MAX_BAR_M + 0.01
    t.shift[1] = [16.1, 0]
    t.ratio[2] = 0
    a = answer(t, Known(), 1.0)
    assert a.answered.tolist() == [False, False, False, True]


def test_coverage_counts_answers_only_and_needs_both_directions():
    t = made_up(4)
    t.wide_signs[:, :2] = 1.0
    t.error_m[:] = [[0.5, 0.5], [0.5, 1.2], [1.2, 0.5], [9, 9]]
    t.ratio[3] = 0
    assert coverage(t, answer(t, Known(), 1.0)) == pytest.approx(1 / 3)


def test_impossible_raises():
    t = made_up()
    t.error_m[:] = 50
    with pytest.raises(ValueError, match="no scale"):
        find_scale(t, Known())


def test_no_answers_is_not_a_scale():
    t = made_up()
    t.ratio[:] = 0
    with pytest.raises(ValueError, match="no scale"):
        find_scale(t, Known())


def test_reasons_only_when_a_signal_supports_them():
    train, t = made_up(1000), made_up(4)
    train.ratio[:], train.neighbor_px[:] = np.linspace(1, 5, 1000), np.linspace(0, 5, 1000)
    t.ratio[:], t.neighbor_px[:] = [1.01, 3, 0, 3], [1, 4.9, 1, 1]
    assert reasons(t, train) == ["two positions score almost the same", "neighbors disagree", "too little to see here",
                                 "the model isn't confident here"]


def test_every_area_counts_the_same():
    from streetshift.bars import find_even_scale

    easy, hard = made_up(20_000, seed=1), made_up(1_000, seed=2)
    hard.error_m *= 2  # its bars are half as wide as they should be
    tables, rule = [easy, hard], Known(0.6)
    scale = find_even_scale(tables, rule)
    each = [coverage(t, answer(t, rule, scale)) for t in tables]
    assert np.mean(each) == pytest.approx(0.90, abs=0.01) and scale > find_scale(easy, rule) + 0.1


def test_an_area_with_no_answers_fails_the_scale():
    from streetshift.bars import find_even_scale

    blank = made_up(1_000)
    blank.ratio[:] = 0
    with pytest.raises(ValueError, match="no scale"):
        find_even_scale([made_up(), blank], Known())
