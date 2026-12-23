import numpy as np
import pytest
import torch
from shapely.geometry import box

from eval.slide_check import judge
from streetshift.layout import Layout, soft_edge


@pytest.mark.parametrize("right, answered, passed", [
    ([0.85, 0.85, 0.85], [0.4] * 3, True),
    ([0.849, 0.85, 0.85], [0.9] * 3, False),
    ([0.80, 0.95, 0.95], [0.4] * 3, True),
    ([0.799, 0.95, 0.95], [0.9] * 3, False),
    ([1.0, 1.0, 1.0], [0.9] * 3, True),  # no top limit
    ([0.9, 0.9, 0.9], [0.3, 0.4, 0.499], False),
    ([0.9, 0.9, float("nan")], [0.9, 0.9, 0.0], False),  # a refused hill is not at 80%
])
def test_line_is_exact(right, answered, passed):
    assert judge(right, answered) is passed


def layout():
    """The real slide's corner of the map, with a made-up outline, one old landslide and sea in the south."""
    height = np.full((480, 560), 50.0)
    height[400:] = 0
    return Layout(box(373000, 3735000, 374800, 3736600), box(376000, 3736000, 376200, 3736200), height)


def test_ground_is_sorted_by_place():
    x = (np.array([373900, 372950, 372800, 376100, 376230, 376260, 373900, 371500]) - 371000) / 0.6
    y = (3738200 - np.array([3735800, 3735800, 3735800, 3736100, 3736100, 3736100, 3733800, 3735800])) / 0.6
    # inside; within 150 m of it; still; in an old landslide; within 50 m of one; still; sea; still, 1.5 km away
    inside, still = layout().sort(x, y)
    assert inside.tolist() == [True] + [False] * 7
    assert still.tolist() == [False, False, True, False, False, True, False, True]


def test_far_ground_is_left_out():
    x, y = np.array([(371100 - 371000) / 0.6]), np.array([(3738200 - 3735800) / 0.6])
    assert not layout().sort(x, y)[1][0]


def test_soft_edge_is_1_inside_0_outside_and_the_same_for_both_libraries():
    weight = soft_edge(box(373000, 3735000, 374800, 3736600), (8000, 9333))
    x = (np.array([373900.0, 372800, 373000, 371010]) - 371000) / 0.6
    y = (3738200 - np.array([3735800.0, 3735800, 3735800, 3738190])) / 0.6
    out = weight(x, y)
    assert out[0] == 1 and out[1] == 0 and out[3] == 0 and 0 < out[2] < 1
    again = weight(torch.tensor(x, dtype=torch.float32)[None], torch.tensor(y, dtype=torch.float32)[None])
    np.testing.assert_allclose(again[0].numpy(), out, atol=1e-3)


def test_one_hill_is_scored_against_the_movement_that_was_added(monkeypatch):
    import eval.slide_check as s
    from streetshift.areas import AREAS
    from tests.test_match import ground

    img, size = ground(2400), (2400, 2400)
    outline = box(371000 + 540, 3738200 - 900, 371000 + 900, 3738200 - 540)
    monkeypatch.setattr(s, "SHAPE", size)
    monkeypatch.setattr(s, "VERSIONS", 2)
    monkeypatch.setattr(s, "load_area", lambda area, year: img)
    monkeypatch.setattr(s, "still_ground", lambda area: np.ones(size, bool))
    flat = Layout(outline, box(0, 0, 1, 1), np.full((480, 560), 50.0))
    hill = s.one_hill(AREAS[0], flat, soft_edge(outline, size), *s.load(s.CHOICE), 0)
    assert np.median(np.abs(hill["error"][hill["answered"][:, 1], 1])) < 0.15
    assert s.share(hill, 1)[0] > 0.9 and s.share({"right": np.array([[0, 1], [0, 1]]), "answered": np.ones((2, 2), bool)}, 1) == (1.0, 1.0)
