import re

import numpy as np
import pytest

from eval.draw_gate_d import for_page
from streetshift import survey
from streetshift.nearby import rows
from streetshift.page import map_cells, patch_entry, pick, reads_right, shares_of_bar, totals
from streetshift.slide import answer_each, measure_at, measure_grid
from tests.test_slide import A, Flat, moved, split

B = moved(tilt=3.0)


class Block:
    """Stands in for the slide's layout: the middle of the made-up picture moves."""

    def sort(self, x, y):
        inside = (np.abs(x - 1200) < 220) & (np.abs(y - 1200) < 220)
        return inside, ~inside


@pytest.fixture(scope="module")
def whole():
    t = measure_grid(A, B)
    inside, outside = split(t)
    return t, inside, rows(t, outside)


def test_cells_agree_with_the_frozen_grid(whole):
    t, inside, ground = whole
    frozen = answer_each(rows(t, inside), ground, Flat(), 1.0)
    cells = map_cells(A, B, Block(), ground, Flat(), 1.0)
    at = {(x, y): i for i, (x, y) in enumerate(zip(cells["x"], cells["y"]))}
    same = [at[x, y] for x, y in zip(t.x[inside], t.y[inside])]
    assert len(cells["x"]) > 3 * inside.sum()
    assert np.allclose([cells["south"][i] for i in same], frozen.moved_m[:, 1], atol=0.01)
    assert np.allclose([cells["south_bar"][i] for i in same], frozen.bars[:, 1], atol=0.01)
    assert set(np.diff(np.unique(cells["x"]))) == {32}


def test_refused_cells_carry_no_number(whole):
    cells = map_cells(A, B, Block(), whole[2], Flat(east=9.0, south=2.0), 1.0)
    assert "answer" not in cells["state"]
    assert set(cells["south"]) == set(cells["south_bar"]) == set(cells["east"]) == set(cells["east_bar"]) == {None}


def test_rough_east_west_goes_up_to_three_meters(whole):
    rule = Flat()
    rule.bars = lambda t: np.stack([np.where((abs(t.x - 1200) < 300) & (abs(t.y - 1200) < 300), 2.5, 0.5), np.full(len(t), 0.3)], 1)
    cells = map_cells(A, B, Block(), whole[2], rule, 1.0)
    assert set(cells["state"]) == {"answer"} and None not in cells["east"]


def one(truth, **more):
    x, y = np.array([1200]), np.array([1200])
    t = measure_at(A, B, x, y)
    ground = rows(measure_grid(A, B), split(measure_grid(A, B))[1])
    return patch_entry(A, B, t, answer_each(t, ground, Flat(), 1.0), 0, truth=truth, **more)


def test_survey_patch_says_what_was_measured_and_not_where():
    entry, pixels = one([0.0, 4.13], kind="survey")
    assert set(entry) == {"kind", "raw", "offset", "south", "bar", "answered", "inside", "truth"}
    assert entry["truth"] == 4.1 and entry["inside"] is True
    assert abs(entry["south"] - 4.0) < 0.15
    assert abs(entry["raw"][1] * 0.6 - entry["offset"][1] - entry["south"]) < 0.011
    assert len(pixels) == 2 * 130 * 130


def test_without_survey_numbers():
    entry, _ = one([0.0, 9.0], kind="survey", numbers=False)
    assert "truth" not in entry and entry["inside"] is False


def test_totals_match_the_sealed_result():
    text = open("docs/results/gate-c-sealed.txt", encoding="utf8").read()
    assert totals(text) == dict(markers=18, moving=15, answered=13, right=13, middle_error=0.312)


def test_the_page_never_asks_for_sealed_markers():
    for file in ("streetshift/page.py", "eval/make_page.py"):
        source = open(file, encoding="utf8").read()
        assert "sealed\")" not in source and survey.RESULT not in source and "allow_sealed" not in source


def made_up_candidates():
    kinds = ["survey"] * 15 + ["refused"] * 16 + ["known shift"] * 14
    wrong = [i == 7 for i in range(15)] + [False] * 16 + [i % 2 == 0 for i in range(14)]
    return kinds, wrong


def test_choice_is_mixed():
    kinds, wrong = made_up_candidates()
    got = pick(kinds, wrong)
    assert got == pick(kinds, wrong) and len(set(got)) == 22
    assert [sum(kinds[i] == k for i in got) for k in ("survey", "refused", "known shift")] == [8, 8, 6]
    assert 7 in got and sum(wrong[i] for i in got if kinds[i] == "known shift") == 3
    assert kinds[got[0]] == "survey" and not wrong[got[0]]


def test_dropped_patches_are_replaced():
    kinds, wrong = made_up_candidates()
    first = pick(kinds, wrong)
    again = pick(kinds, wrong, dropped={first[0], 7})
    assert len(again) == 22 and not {first[0], 7} & set(again)


def page_sections():
    html = open("web/page/index.html", encoding="utf8").read()
    return "".join(re.search(rf'<section id="{name}">.*?</section>', html, re.S)[0] for name in ("tested", "compared", "quake", "failures"))


def test_page_numbers_match_results():
    quoted = re.findall(r'data-from="([^"]+)">([^<]+)<', page_sections())
    assert len(quoted) > 15
    for file, words in quoted:
        held = [float(n) for n in re.findall(r"\d+\.?\d*", open(file, encoding="utf8").read())]
        for number in re.findall(r"\d+\.?\d*", words):
            places = len(number.partition(".")[2])
            assert any(round(h + 1e-9, places) == float(number) for h in held), f"{words} is not in {file}"


def test_every_number_in_the_results_says_where_it_is_from():
    bare = re.sub(r'<\w+ data-from="[^"]+">[^<]+<|<svg.*?</svg>|<[^>]+>', " ", page_sections(), flags=re.S)
    assert not re.findall(r"\d", bare)


def test_shown_numbers_agree_with_the_verdict():
    assert not reads_right(dict(south=-1.33, bar=0.67, truth=-0.7, inside=False))  # reads as 1.3 - 0.7 = 0.6, inside 0.7
    assert reads_right(dict(south=0.78, bar=0.64, truth=2.2, inside=False))
    assert reads_right(dict(south=4.08, bar=0.73, truth=4.2, inside=True))
    assert reads_right(dict(south=None, bar=None))


def test_chart_cannot_be_joined_with_the_patches():
    rows = shares_of_bar([0.09, -1.44, 0.3], [1.08, 0.64, 0.6])
    assert rows == [-2.25, 0.08, 0.5]  # sorted, and no bar beside them


def test_the_fault_chart_shows_every_answer_and_no_blocked_styles():  # and one dot of each kind in the legend
    svg = for_page()
    assert svg.count('class="ours"') == 45 + 41 + 1 and svg.count('class="bar"') == 45 + 41
    assert svg.count('class="usgs"') > 38 + 36  # the map also has places where the tool gave no answer
    assert "style=" not in svg and "nan" not in svg  # the page's security header blocks inline styles
