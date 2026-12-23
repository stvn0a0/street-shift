"""The browser build, run through Node."""

import json
import subprocess

import numpy as np
import pytest

from core.build import build
from streetshift import fast
from tests.test_match import ground


def in_browser_code(folder, a, b, xs, ys, repeats=1):
    """Match the patches with web/match.mjs. Each cut is 130 x 130, one pixel wider than the patch all round."""
    cuts = np.stack([[p[y - 65 : y + 65, x - 65 : x + 65] for p in (a, b)] for x, y in zip(xs, ys)])
    (folder / "cuts.bin").write_bytes(cuts.astype("<f4").tobytes())
    out = subprocess.run(["node", "tests/browser_match.mjs", str(build()[1]), str(folder / "cuts.bin"), str(repeats)],
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def pair():
    a = ground(900)
    b = np.roll(a, (4, -6), (0, 1)) + np.random.default_rng(8).normal(0, 25, a.shape).astype(np.float32)
    b[100:500, 100:400] = 0  # some blank and half-blank patches
    x, y = np.meshgrid(np.linspace(70, 829, 10).astype(int), np.linspace(70, 829, 5).astype(int))
    return a, b, x.ravel(), y.ravel()


def test_wasm_matches_library(pair, tmp_path):
    got, want = in_browser_code(tmp_path, *pair), fast.match(*pair)
    assert len(got["shift"]) == 50 and (want.ratio == 0).any() and (want.ratio > 2).any()
    assert np.abs(np.array(got["shift"]) - want.shift).max() < 0.001
    np.testing.assert_allclose(got["ratio"], want.ratio, rtol=1e-3)
    np.testing.assert_allclose(got["score"], want.score_map[-1].ravel(), atol=1e-4)


def test_no_growth(pair, tmp_path):
    got = in_browser_code(tmp_path, *pair, repeats=20)  # 1,000 matches
    assert got["memory_after"] == got["memory_before"]


def test_small_file():
    assert build()[1].stat().st_size < 200_000
