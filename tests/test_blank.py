"""A photo with a hole in it: no judge may trust what was 'measured' there."""

import numpy as np
import pytest
import torch

from streetshift.dataset import LONELY, measure
from streetshift.net import NetJudge, TrustNet
from streetshift.pairs import add_shift
from streetshift.rivals import RIVALS, Trees
from tests.test_match import ground


@pytest.fixture(scope="module")
def holed():
    a = ground(1600)
    b = np.roll(a, 1, axis=1) + np.random.default_rng(3).normal(0, 8, a.shape)
    b[500:1100, 500:1100] = 0
    t = measure(add_shift(a, b, 5, False), np.ones(a.shape, bool), np.zeros((3, 2)), "a")
    return t, t.ratio == 0


def test_there_are_blank_and_real_patches(holed):
    t, blank = holed
    assert blank.sum() >= 9 and (~blank).sum() > 100


def test_blank_patches_are_not_neighbors(holed):
    t, blank = holed
    assert (t.neighbor_px[blank] == LONELY).all()
    assert (t.wide[blank][:, 6, 6, 3] == 0).all()
    assert np.isfinite(t.wide).all() and np.isfinite(t.wide_signs).all() and np.isfinite(t.error_m).all()


def test_every_judge_puts_blank_patches_last(holed, tmp_path):
    t, blank = holed
    torch.manual_seed(0)
    torch.save(TrustNet().state_dict(), tmp_path / "net.pt")
    judges = {n: make().fit(t) for n, make in RIVALS.items()} | {"trees": Trees().fit(t), "network": NetJudge(tmp_path / "net.pt")}
    for name, judge in judges.items():
        risk = judge.risk(t)
        assert risk[blank].min() > risk[~blank].max(), name
        assert np.isinf(judge.bars(t)[blank]).all() and np.isfinite(judge.bars(t)[~blank]).all(), name
