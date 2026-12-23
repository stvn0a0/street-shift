import json
import re

import numpy as np
import pytest

from eval.marking import build_page, choose, read_answers, score
from tests.tables import made_up


def tables():
    out = []
    for i, name in enumerate("abcd"):
        t = made_up(400, seed=i, area=name)
        t.error_m[:] = np.random.default_rng(i).choice([0.3, 1.5, 4.0], 400)[:, None] * [1, 0]
        t.patch_a = np.random.default_rng(i).integers(0, 255, (400, 128, 128), dtype=np.uint8)
        t.patch_b = t.patch_a.copy()
        out.append(t)
    return out


def test_mix_is_fixed():
    ts = tables()
    picks = choose(ts)
    miss = np.array([ts[k].miss_m[i] for k, i in picks])
    assert len(picks) == 60 and (miss < 1).sum() == 30 and (miss > 2).sum() == 30
    assert len(set(picks)) == 60 and picks == choose(ts) and {k for k, _ in picks} == {0, 1, 2, 3}
    assert 5 < (miss[:30] > 2).sum() < 25  # shuffled, not good ones first


def test_answers_are_not_in_the_page(tmp_path):
    page, key = build_page(tables(), tmp_path / "page.html", tmp_path / "key.json")
    text = re.sub(r"data:image/png;base64,[A-Za-z0-9+/=]+", "", page.read_text(encoding="utf8"))
    assert page.read_text(encoding="utf8").count("data:image/png") == 120
    assert not re.search(r"miss|error|meter|\barea\b|https?:", text, re.I)
    assert len(json.loads(key.read_text())) == 60


def test_score_reads_pasted_text(tmp_path):
    _, key = build_page(tables(), tmp_path / "page.html", tmp_path / "key.json")
    truth = json.loads(key.read_text())
    right = " ".join(f"{i + 1}{'T' if k['miss_m'] < 1 else 'D'}" for i, k in enumerate(truth))
    r = score(f"Here are mine:\n{right}\n", truth)
    assert r == dict(marked=60, right=60, good_trusted=30, bad_trusted=0)
    assert score("1T, 2t 3D", truth)["marked"] == 3
    assert read_answers("1T 1D") == {1: False}  # the last word counts


def test_nothing_marked_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no answers"):
        score("hello", [])
