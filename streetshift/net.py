"""A small network that looks at one match and says how large its error is likely to be."""

import numpy as np
import torch
from torch import nn

from streetshift.dataset import Table
from streetshift.rivals import signals

TAIL = 3.0  # Student-t degrees of freedom: errors are mostly small, sometimes huge
SIGNS = 9
T90 = 2.3534  # 90% of a Student-t with 3 degrees of freedom lies within this many scales


def prepare(patch: torch.Tensor) -> torch.Tensor:
    """Each patch to mean 0 and spread 1, so exposure doesn't matter."""
    p = patch.float()
    return (p - p.mean((1, 2), keepdim=True)) / p.std((1, 2), keepdim=True).clamp_min(1.0)


def block(cin: int, cout: int) -> nn.Sequential:
    return nn.Sequential(nn.Conv2d(cin, cout, 3, stride=2, padding=1), nn.GroupNorm(8, cout), nn.GELU(),
                         nn.Conv2d(cout, cout, 3, padding=1), nn.GroupNorm(8, cout), nn.GELU())


class TrustNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.photos = nn.Sequential(block(2, 16), block(16, 32), block(32, 64), block(64, 96), block(96, 128))
        self.scores = nn.Sequential(block(1, 16), block(16, 32), block(32, 64))
        self.around = nn.Sequential(nn.Conv2d(4, 32, 3, padding=1), nn.GELU(), nn.Conv2d(32, 64, 3, padding=1),
                                    nn.GroupNorm(8, 64), nn.GELU(), nn.Conv2d(64, 64, 3, padding=1), nn.GELU())
        self.head = nn.Sequential(nn.Linear(2 * 128 + 2 * 64 + 3 * 64 + SIGNS, 128), nn.GELU(), nn.Dropout(0.1), nn.Linear(128, 2))
        self.register_buffer("mean", torch.zeros(SIGNS))
        self.register_buffer("spread", torch.ones(SIGNS))

    @staticmethod
    def pool(x: torch.Tensor) -> torch.Tensor:
        return torch.cat([x.mean((2, 3)), x.amax((2, 3))], 1)

    def forward(self, patch_a, patch_b, score_map, wide, sig) -> torch.Tensor:
        seen = self.pool(self.photos(torch.stack([patch_a, patch_b], 1)))
        peak = self.pool(self.scores(score_map[:, None]))
        moves = torch.cat([torch.asinh(wide[..., :2]), wide[..., 2:]], 3).permute(0, 3, 1, 2)
        area = self.around(moves)
        area = torch.cat([self.pool(area), area[:, :, 6, 6]], 1)  # overall, plus right around the patch
        return self.head(torch.cat([seen, peak, area, (sig - self.mean) / self.spread], 1)).clamp(-6, 4)


def t_loss(log_scale: torch.Tensor, error_m: torch.Tensor) -> torch.Tensor:
    """How surprising the true errors are under the stated scales (east plus south)."""
    r = error_m / log_scale.exp()
    return (log_scale + (TAIL + 1) / 2 * torch.log1p(r**2 / TAIL)).sum(1).mean()


def flip(a, b, m, east: torch.Tensor, south: torch.Tensor):
    """Mirror some matches. Never turn them: sideways and north-south errors differ."""
    def one(x):
        x = torch.where(east[:, None, None], x.flip(2), x)
        return torch.where(south[:, None, None], x.flip(1), x)
    return one(a), one(b), one(m)


def flip_wide(w: torch.Tensor, east: torch.Tensor, south: torch.Tensor) -> torch.Tensor:
    """Mirror the wider view. Mirroring also reverses the moves in that direction."""
    back_e, back_s = (torch.tensor(v, device=w.device) for v in ([-1.0, 1, 1, 1], [1.0, -1, 1, 1]))
    w = torch.where(east[:, None, None, None], w.flip(2) * back_e, w)
    return torch.where(south[:, None, None, None], w.flip(1) * back_s, w)


def to_device(t: Table, idx: np.ndarray, sig: np.ndarray, dev: str):
    a, b = (prepare(torch.as_tensor(np.asarray(p[idx])).to(dev)) for p in (t.patch_a, t.patch_b))
    m = torch.as_tensor(np.asarray(t.score_map[idx])).to(dev).float() / 127
    w = torch.as_tensor(np.asarray(t.wide[idx])).to(dev).float()
    return a, b, m, w, torch.as_tensor(sig[idx], dtype=torch.float32, device=dev)


@torch.no_grad()
def log_scales(net: TrustNet, t: Table, batch: int = 1024) -> torch.Tensor:
    net.eval()
    dev, sig = next(net.parameters()).device.type, signals(t)
    return torch.cat([net(*to_device(t, np.arange(s, min(s + batch, len(t))), sig, dev)) for s in range(0, len(t), batch)])


class NetJudge:
    """A trained network with the same two questions as a simple rule: risk and bars."""

    def __init__(self, path):
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.net = TrustNet().to(dev)
        self.net.load_state_dict(torch.load(path, map_location=dev, weights_only=True))

    def scales(self, t: Table) -> np.ndarray:
        return log_scales(self.net, t).exp().cpu().numpy()

    def risk(self, t: Table) -> np.ndarray:
        return np.where(t.blank, np.inf, np.hypot(*self.scales(t).T))

    def bars(self, t: Table) -> np.ndarray:
        return np.where(t.blank[:, None], np.inf, T90 * self.scales(t))
