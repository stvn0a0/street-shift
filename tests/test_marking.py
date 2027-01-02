import json
import re
import runpy
import sys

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


@pytest.mark.filterwarnings("ignore:.*found in sys.modules")
def test_nothing_given_is_an_error(monkeypatch):
    with pytest.raises(ValueError, match="no answers"):
        score("hello", [])
    for script in ("marking", "gate_b2", "gate_c", "repair_bars"):
        for words in ([], ["hello"], ["score"] if script == "marking" else ["new", "old"]):
            monkeypatch.setattr(sys, "argv", [script, *words])
            with pytest.raises(SystemExit, match=f"python -m eval.{script} "):  # how to use it, before any work starts
                runpy.run_module(f"eval.{script}", run_name="__main__")


def test_the_rule_gets_the_same_number_of_trusts():
    from eval.marking import same_count

    key = [dict(miss_m=m) for m in (0.2, 0.4, 3.0, 5.0)]
    assert same_count(np.array([0.1, 0.9, 0.5, 2.0]), {1: True, 2: True, 3: False, 4: False}) == "1T 2D 3T 4D"
    assert same_count(np.array([0.1, 0.9, 0.5, 2.0]), {2: True, 4: False}) == "2T 4D"
    assert score(same_count(np.array([0.1, 0.2, 0.5, 2.0]), {1: True, 2: False, 3: True, 4: False}), key)["right"] == 4
