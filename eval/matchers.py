"""Two other ways to measure the same shifts, for comparison only: plain correlation, and a pretrained flow network."""

import json

import numpy as np
import torch

from streetshift.areas import AREAS, Area
from streetshift.dataset import TABLES, plane_at
from streetshift.fetch import PX, load_area, slug
from streetshift.match import SEARCH, WINDOW, parabola
from streetshift.pairs import add_shift, device

TILE, STRIDE = 1024, 768
HALF = WINDOW // 2


@torch.no_grad()
def plain_correlation(a, b, xs, ys, batch: int = 1024) -> np.ndarray:
    """Textbook matching: brightness against brightness, best whole pixel, then a parabola."""
    dev = device()
    a, b = (torch.as_tensor(p, dtype=torch.float32, device=dev) for p in (a, b))
    hann = torch.hann_window(WINDOW, device=dev)
    along = torch.arange(WINDOW, device=dev) - HALF
    out = []
    for s in range(0, len(xs), batch):
        x = torch.as_tensor(np.asarray(xs[s : s + batch]).astype(int), device=dev)[:, None, None] + along[None, None]
        y = torch.as_tensor(np.asarray(ys[s : s + batch]).astype(int), device=dev)[:, None, None] + along[None, :, None]
        pa, pb = ((p[y, x] - p[y, x].mean((1, 2), keepdim=True)) * hann[:, None] * hann for p in (a, b))
        score = torch.fft.fftshift(torch.fft.ifft2(torch.fft.fft2(pb) * torch.fft.fft2(pa).conj()).real, dim=(1, 2))
        inner = score[:, HALF - SEARCH : HALF + SEARCH + 1, HALF - SEARCH : HALF + SEARCH + 1]
        where = inner.reshape(len(inner), -1).argmax(1)
        side, n = 2 * SEARCH + 1, torch.arange(len(inner), device=dev)
        r, c = where // side + HALF - SEARCH, where % side + HALF - SEARCH
        top = score[n, r, c]
        dx = parabola(score[n, r, c - 1], top, score[n, r, c + 1])
        dy = parabola(score[n, r - 1, c], top, score[n, r + 1, c])
        out.append(torch.stack([c - HALF + dx, r - HALF + dy], 1).cpu())
    return torch.cat(out).numpy().astype(float)


def tiles(x, y, shape):
    """Cut the photo into overlapping tiles and give every point to the tile it is most central in."""
    lefts, tops = (np.unique(np.append(np.arange(0, n - TILE, STRIDE), n - TILE)) for n in (shape[1], shape[0]))
    col = np.abs(x[:, None] - lefts - TILE / 2).argmin(1)
    row = np.abs(y[:, None] - tops - TILE / 2).argmin(1)
    for r, top in enumerate(tops):
        for c, left in enumerate(lefts):
            which = np.flatnonzero((row == r) & (col == c))
            if len(which):
                yield int(left), int(top), which


@torch.no_grad()
def raft(a, b, xs, ys) -> np.ndarray:
    """torchvision's pretrained RAFT: the middle flow over the same window our matcher sees."""
    from torchvision.models.optical_flow import Raft_Large_Weights, raft_large

    dev = device()
    net = raft_large().to(dev).eval()
    weights = Raft_Large_Weights.DEFAULT.get_state_dict(progress=False, check_hash=True, weights_only=True)
    net.load_state_dict(weights)
    out = np.empty((len(xs), 2))
    for left, top, which in tiles(xs, ys, a.shape):
        pair = [torch.as_tensor(p[top : top + TILE, left : left + TILE], dtype=torch.float32, device=dev)
                .clamp(0, 255).div(127.5).sub(1).expand(1, 3, TILE, TILE) for p in (a, b)]
        flow = net(*pair)[-1][0]
        for i in which:
            x, y = int(xs[i]) - left, int(ys[i]) - top
            out[i] = flow[:, y - HALF : y + HALF, x - HALF : x + HALF].flatten(1).median(1).values.cpu().numpy()
    return out


def other_errors(area: Area, table, years, versions: int, seed: int, deform: bool = False, slide: bool = False) -> dict[str, np.ndarray]:
    """Miss in meters of both methods on exactly the matches in a table made with build()."""
    folder = TABLES / f"{slug(area)}_{years[0]}-{years[1]}_v{versions}_d{100 * deform}_l{100 * slide}_s{seed}"
    plane = np.array(json.loads((folder / "done.json").read_text())["plane_px"])
    a, b = load_area(area, years[0]), load_area(area, years[1])
    starts = np.flatnonzero(np.diff(table.y.astype(int)) < 0) + 1  # each version starts again at the top
    parts = np.split(np.arange(len(table)), starts)
    assert len(parts) == versions
    miss = {"plain correlation": np.empty(len(table)), "RAFT": np.empty(len(table))}
    for v, rows in enumerate(parts):
        key = int(np.random.SeedSequence([seed, AREAS.index(area), years[0], v]).generate_state(1)[0])
        pair, x, y = add_shift(a, b, key, deform, slide), table.x[rows], table.y[rows]
        assert np.allclose(pair.true_shift(x, y), table.true[rows])
        for name, method in (("plain correlation", plain_correlation), ("RAFT", raft)):
            gap = method(pair.a, pair.b, x, y) - table.true[rows] - plane_at(plane, x, y)
            miss[name][rows] = np.hypot(*gap.T) * PX
    return miss
