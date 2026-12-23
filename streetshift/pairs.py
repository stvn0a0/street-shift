"""Give two real photos a known extra shift, so the right answer is known."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F

LIMIT = 16.0  # pixels, each direction
CELL = 512
STRETCH, TURN, OFFSET = 0.01, np.radians(1.0), 4.0
SLIDE_MOVE = 12.0  # pixels, about 7 m


def device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


@torch.no_grad()
def warp(img: np.ndarray, field: Callable) -> np.ndarray:
    """Move what is in img by field(x, y) pixels (+x east, +y south)."""
    dev = device()
    h, w = img.shape
    src = torch.as_tensor(img, dtype=torch.float32, device=dev)[None, None]
    y, x = torch.meshgrid(torch.arange(h, device=dev, dtype=torch.float32),
                          torch.arange(w, device=dev, dtype=torch.float32), indexing="ij")
    dx, dy = field(x, y)
    at = torch.stack([(x - dx) * 2 / (w - 1) - 1, (y - dy) * 2 / (h - 1) - 1], -1)[None]
    return F.grid_sample(src, at, mode="bicubic", padding_mode="border", align_corners=True)[0, 0].cpu().numpy()


@dataclass
class Added:
    a: np.ndarray
    b: np.ndarray
    moved: str  # which photo got the big move
    true_shift: Callable[[np.ndarray, np.ndarray], np.ndarray]


def cell_field(base, shape, rng, deform):
    """The move at each point of photo b: one base shift, plus each cell's own stretch, turn and offset."""
    rows, cols = shape[0] // CELL + 1, shape[1] // CELL + 1
    k = 1.0 if deform else 0.0
    m = rng.uniform(-STRETCH, STRETCH, (rows, cols, 2)) * k
    t = rng.uniform(-TURN, TURN, (rows, cols)) * k
    o = rng.uniform(-OFFSET, OFFSET, (rows, cols, 2)) * k

    def field(x, y):
        torchy = torch.is_tensor(x)
        lib = torch if torchy else np
        put = (lambda v: torch.as_tensor(v, dtype=x.dtype, device=x.device)) if torchy else np.asarray
        c = lib.clip(lib.floor(x / CELL), 0, cols - 1)
        r = lib.clip(lib.floor(y / CELL), 0, rows - 1)
        ci, ri = (c.long(), r.long()) if torchy else (c.astype(int), r.astype(int))
        u, v = x - (c + 0.5) * CELL, y - (r + 0.5) * CELL
        mm, tt, oo = put(m)[ri, ci], put(t)[ri, ci], put(o)[ri, ci]
        return (base[0] + oo[..., 0] + mm[..., 0] * u - tt * v,
                base[1] + oo[..., 1] + mm[..., 1] * v + tt * u)

    return field


def slide_field(shape, rng):
    """One to three hillsides, 300 m to 1.6 km across, that each move on their own. Edges are sharp or gradual."""
    blobs = []
    for _ in range(rng.integers(1, 4)):
        way, far = rng.uniform(0, 2 * np.pi), rng.uniform(2, SLIDE_MOVE)
        blobs.append(dict(x=rng.uniform(0, shape[1]), y=rng.uniform(0, shape[0]), half=rng.uniform(250, 1330, 2),
                          edge=np.exp(rng.uniform(np.log(5), np.log(300))), east=far * np.cos(way), south=far * np.sin(way)))

    def field(x, y):
        lib, east, south = (torch if torch.is_tensor(x) else np), 0.0, 0.0
        for b in blobs:
            r = lib.sqrt(((x - b["x"]) / b["half"][0]) ** 2 + ((y - b["y"]) / b["half"][1]) ** 2)
            w = lib.clip((1 - r) * min(b["half"]) / b["edge"] + 0.5, 0, 1)
            w = w * w * (3 - 2 * w)
            east, south = east + w * b["east"], south + w * b["south"]
        return east, south

    return field


def follow(xs, ys, field, shift_a, start) -> np.ndarray:
    """Where ground seen at (xs, ys) in photo a went in photo b. NaN if too far, or lost in a crack."""
    x, y = np.asarray(xs, float), np.asarray(ys, float)
    px, py = x + start[0], y + start[1]
    for _ in range(12):
        dx, dy = field(px, py)
        nx, ny = x - shift_a[0] + dx, y - shift_a[1] + dy
        step = np.hypot(nx - px, ny - py)
        px, py = nx, ny
    out = np.stack([px - x, py - y], 1)
    out[(step > 0.01) | (np.abs(out) > LIMIT).any(1)] = np.nan
    return out


def add_shift(a: np.ndarray, b: np.ndarray, seed: int, deform: bool, slide: bool = False) -> Added:
    rng = np.random.default_rng(seed)
    total = rng.uniform(-LIMIT, LIMIT, 2) * (0.5 if slide else 1.0)  # leave room for the slide itself
    small = rng.uniform(-0.5, 0.5, 2)
    moved = "ab"[rng.integers(2)]
    shift_a, shift_b = (small + total, small) if moved == "a" else (small, small + total)
    cells = cell_field(shift_b, a.shape, rng, deform)
    sliding = slide_field(a.shape, rng) if slide else lambda x, y: (0.0, 0.0)

    def field_b(x, y):
        (e1, s1), (e2, s2) = cells(x, y), sliding(x, y)
        return e1 + e2, s1 + s2

    def true_shift(xs, ys) -> np.ndarray:
        return follow(xs, ys, field_b, shift_a, total)

    def flat(x, y):
        return torch.full_like(x, shift_a[0]), torch.full_like(y, shift_a[1])

    return Added(warp(a, flat), warp(b, field_b), moved, true_shift)


def add_inside(a: np.ndarray, b: np.ndarray, seed: int, weight: Callable) -> Added:
    """Move, stretch and slide only the ground where weight(x, y) is over 0. Everything else stays put."""
    rng = np.random.default_rng(seed)
    small, way, far = rng.uniform(-0.5, 0.5, 2), rng.uniform(0, 2 * np.pi), rng.uniform(2, SLIDE_MOVE)
    whole = far * np.cos(way), far * np.sin(way)
    cells, sliding = cell_field(whole, a.shape, rng, True), slide_field(a.shape, rng)

    def field_b(x, y):
        (e1, s1), (e2, s2), w = cells(x, y), sliding(x, y), weight(x, y)
        return small[0] + w * (e1 + e2), small[1] + w * (s1 + s2)

    def flat(x, y):
        return torch.full_like(x, small[0]), torch.full_like(y, small[1])

    return Added(warp(a, flat), warp(b, field_b), "b", lambda xs, ys: follow(xs, ys, field_b, small, (0.0, 0.0)))
