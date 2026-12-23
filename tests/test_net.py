import numpy as np
import torch
from sklearn.metrics import roc_auc_score

from streetshift.dataset import Table
from streetshift.net import NetJudge, TrustNet, flip, prepare, t_loss
from streetshift.train import train
from tests.test_match import ground


def small_table(n, seed):
    """Noise in photo two causes the error. The simple signals say nothing."""
    rng = np.random.default_rng(seed)
    img = ground(700)
    at = rng.integers(0, 700 - 128, (n, 2))
    a = np.stack([img[r : r + 128, c : c + 128] for r, c in at])
    bad = rng.random(n) < 0.3
    b = np.where(bad[:, None, None], rng.uniform(1, 255, a.shape), a)
    zeros = np.zeros((n, 2))
    return Table(x=np.arange(n), y=np.arange(n), area=np.full(n, "a"), block=np.full(n, "a/0/0"), shift=zeros, true=zeros,
                 error_m=rng.normal(size=(n, 2)) * np.where(bad, 5.0, 0.1)[:, None], ratio=np.full(n, 2.0),
                 back_px=np.full(n, 0.1), neighbor_px=np.full(n, 0.1), patch_a=a.astype(np.uint8), patch_b=b.astype(np.uint8),
                 score_map=np.zeros((n, 41, 41), np.int8), wide=np.zeros((n, 13, 13, 4), np.float32),
                 wide_signs=np.zeros((n, 6))), bad


def test_size():
    assert sum(p.numel() for p in TrustNet().parameters()) < 1_000_000


def test_loss_prefers_right_scale():
    torch.manual_seed(0)
    error = torch.distributions.StudentT(3.0).sample((20000, 2)) * 0.7
    right = torch.full((20000, 2), float(np.log(0.7)))
    loss = [t_loss(right + np.log(k), error).item() for k in (0.2, 1.0, 5.0)]
    assert loss[1] < loss[0] and loss[1] < loss[2]


def test_blank_patch_finite():
    blank = torch.zeros(4, 128, 128, dtype=torch.uint8)
    out = TrustNet().eval()(prepare(blank), prepare(blank), torch.zeros(4, 41, 41), torch.zeros(4, 13, 13, 4), torch.zeros(4, 9))
    assert out.shape == (4, 2) and torch.isfinite(out).all()


def test_flip_mirrors_everything_together():
    a = torch.arange(128.0).repeat(2, 128, 1)
    m = torch.arange(41.0).repeat(2, 41, 1)
    fa, fb, fm = flip(a, a, m, torch.tensor([True, False]), torch.tensor([False, False]))
    assert fa[0, 0, 0] == 127 and fm[0, 0, 0] == 40 and torch.equal(fa, fb)
    assert torch.equal(fa[1], a[1]) and torch.equal(fm[1], m[1])


def test_learns_tiny_problem(tmp_path):
    tune, _ = small_table(256, 1)
    path = train([small_table(512, 0)[0]], tune, seed=0, epochs=12, batch=64, out=tmp_path / "net.pt")
    test, bad = small_table(256, 2)
    judge = NetJudge(path)
    risk, bars = judge.risk(test), judge.bars(test)
    assert roc_auc_score(bad, risk) > 0.9
    assert bars.shape == (256, 2) and bars[bad].mean() > 3 * bars[~bad].mean()


def test_flip_mirrors_the_wider_view():
    from streetshift.net import flip_wide

    w = torch.zeros(1, 13, 13, 4)
    w[0, 6, 8] = torch.tensor([3.0, -1.0, 0.5, 1.0])  # two steps east, moved further east
    out = flip_wide(w, torch.tensor([True]), torch.tensor([False]))
    assert out[0, 6, 4].tolist() == [-3.0, -1.0, 0.5, 1.0]
    out = flip_wide(w, torch.tensor([False]), torch.tensor([True]))
    assert out[0, 6, 8].tolist() == [3.0, 1.0, 0.5, 1.0]


def test_learns_from_the_wider_view(tmp_path):
    def far_apart(n, seed):
        t, _ = small_table(n, seed)
        bad = np.random.default_rng(seed + 50).random(n) < 0.3
        t.patch_b = t.patch_a.copy()
        t.wide[bad, :, :, 0] = 6.0
        t.error_m = np.random.default_rng(seed).normal(size=(n, 2)) * np.where(bad, 5.0, 0.1)[:, None]
        return t, bad

    path = train([far_apart(512, 0)[0]], far_apart(256, 1)[0], seed=0, epochs=12, batch=64, out=tmp_path / "net.pt")
    test, bad = far_apart(256, 2)
    assert roc_auc_score(bad, NetJudge(path).risk(test)) > 0.9
