"""Build the table of matches: what was measured, what was true, and simple warning signs."""

import json
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np

from streetshift.areas import AREAS, Area
from streetshift.fetch import PX, load_area, slug
from streetshift.mask import still_ground
from streetshift.match import STEP, WINDOW, match
from streetshift.pairs import Added, add_shift

HALF = WINDOW // 2
MARGIN = HALF + 24  # room for the patch wherever the search can move it
BLOCK_M = 500
LONELY = 20.0  # neighbor_px when there are too few neighbors to ask
TABLES = Path("data/tables")
BIG = ("patch_a", "patch_b", "score_map", "wide")
REACH = 6  # patches each way in the wider view, about 230 m


@dataclass
class Table:
    x: np.ndarray  # patch center in photo a, pixels
    y: np.ndarray
    area: np.ndarray
    block: np.ndarray  # 500 m square of ground, for resampling
    shift: np.ndarray  # measured, pixels (east, south)
    true: np.ndarray  # added, pixels
    error_m: np.ndarray  # (N, 2) measured minus true, meters (east, south)
    ratio: np.ndarray
    back_px: np.ndarray
    neighbor_px: np.ndarray
    patch_a: np.ndarray | None  # (N, 128, 128) uint8
    patch_b: np.ndarray | None  # moved back by the measured shift, to the nearest pixel
    score_map: np.ndarray | None
    wide: np.ndarray | None  # (N, 13, 13, 4) how the patches around moved, see around_field
    wide_signs: np.ndarray  # (N, 6) a summary of it for the simple rules

    def __len__(self) -> int:
        return len(self.x)

    @property
    def blank(self) -> np.ndarray:
        """Patches with nothing in them, so nothing was measured."""
        return self.ratio == 0

    @property
    def miss_m(self) -> np.ndarray:
        return np.hypot(*self.error_m.T)


def join(tables: list[Table]) -> Table:
    """Stack the small columns of several tables. Photos stay behind, because they are large."""
    small = {f.name: np.concatenate([getattr(t, f.name) for t in tables]) for f in fields(Table) if f.name not in BIG}
    return Table(**small, patch_a=None, patch_b=None, score_map=None, wide=None)


def versions(t: Table) -> np.ndarray:
    """Which made-up version each row belongs to: rows start again at the top of the photo each time."""
    return np.concatenate([[0], np.cumsum(np.diff(t.y.astype(int)) < 0)])


def grid_axis(length: int) -> np.ndarray:
    return np.arange(MARGIN, length - MARGIN + 1, STEP)


def grid_points(shape) -> tuple[np.ndarray, np.ndarray]:
    x, y = np.meshgrid(grid_axis(shape[1]), grid_axis(shape[0]))
    return x.ravel(), y.ravel()


def plane_terms(x, y) -> np.ndarray:
    return np.stack([np.ones(len(x)), (np.asarray(x) - 2500) / 2500, (np.asarray(y) - 2500) / 2500], 1)


def plane_at(plane: np.ndarray, x, y) -> np.ndarray:
    return plane_terms(x, y) @ plane


def fit_plane(x, y, shift: np.ndarray) -> np.ndarray:
    """A slight overall tilt between two photos, fitted so that bad matches barely count."""
    terms, weight = plane_terms(x, y), np.ones(len(x))
    for _ in range(40):
        w = np.sqrt(weight)[:, None]
        plane = np.linalg.lstsq(terms * w, shift * w, rcond=None)[0]
        weight = 1 / np.maximum(np.hypot(*(shift - terms @ plane).T), 0.05)
    return plane


def neighbor_gap(shift: np.ndarray, rows: int, cols: int) -> np.ndarray:
    """How far each patch's shift is from the middle of its (up to 8) neighbors' shifts."""
    padded = np.full((rows + 2, cols + 2, 2), np.nan)
    padded[1:-1, 1:-1] = shift.reshape(rows, cols, 2)
    around = np.stack([padded[1 + r : rows + 1 + r, 1 + c : cols + 1 + c]
                       for r in (-1, 0, 1) for c in (-1, 0, 1) if (r, c) != (0, 0)])
    count = np.isfinite(around[..., 0]).sum(0)
    middle = np.zeros((rows, cols, 2))
    enough = count >= 3
    middle[enough] = np.nanmedian(around[:, enough], axis=0)
    gap = np.hypot(*(shift.reshape(rows, cols, 2) - middle).transpose(2, 0, 1))
    return np.where(enough & np.isfinite(gap), gap, LONELY).ravel()


def around_field(shift: np.ndarray, ratio: np.ndarray, rows: int, cols: int, which: np.ndarray) -> np.ndarray:
    """For each chosen patch, the 13 x 13 patches around it: extra move east and south (pixels, compared with
    the patch itself), log peak ratio, and 1 where there is a patch with something in it."""
    side = 2 * REACH + 1
    grid = np.zeros((rows + 2 * REACH, cols + 2 * REACH, 4), np.float32)
    inner = grid[REACH : REACH + rows, REACH : REACH + cols]
    inner[..., :2] = shift.reshape(rows, cols, 2)
    inner[..., 2] = np.log(np.maximum(ratio, 0.05)).reshape(rows, cols)
    inner[..., 3] = 1
    inner[ratio.reshape(rows, cols) == 0] = 0
    r, c = np.divmod(which, cols)
    steps = np.arange(side)
    out = grid[(r[:, None] + steps)[:, :, None], (c[:, None] + steps)[:, None, :]]
    out[..., :2] = (out[..., :2] - shift[which][:, None, None]) * out[..., 3:]
    return out


def wide_signs(wide: np.ndarray) -> np.ndarray:
    """For rings 1-2, 3-4 and 5-6 steps out: how far their middle move is from the patch, and how much they disagree."""
    far = np.maximum(*np.abs(np.mgrid[-REACH : REACH + 1, -REACH : REACH + 1]))
    signs = []
    for r in (2, 4, 6):
        ring = (far > r - 2) & (far <= r)
        move = np.where(wide[:, ring, 3:] > 0, wide[:, ring, :2], np.nan)
        known = np.isfinite(move[..., 0]).sum(1) >= 3
        gap, spread = np.full(len(wide), LONELY), np.full(len(wide), LONELY)
        middle = np.nanmedian(move[known], axis=1)
        gap[known] = np.hypot(*middle.T)
        spread[known] = np.nanmedian(np.hypot(*(move[known] - middle[:, None]).transpose(2, 0, 1)), axis=1)
        signs += [gap, spread]
    return np.stack(signs, 1)


def cut(img: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    out = np.empty((len(x), WINDOW, WINDOW), np.uint8)
    for i, (cx, cy) in enumerate(zip(x, y)):
        out[i] = np.clip(np.rint(img[cy - HALF : cy + HALF, cx - HALF : cx + HALF]), 0, 255)
    return out


def measure(pair: Added, ok: np.ndarray, plane: np.ndarray, name: str) -> Table:
    x, y = grid_points(pair.a.shape)
    rows, cols = len(grid_axis(pair.a.shape[0])), len(grid_axis(pair.a.shape[1]))
    m = match(pair.a, pair.b, x, y)
    to = np.rint(m.shift).astype(int)
    back = match(pair.b, pair.a, x + to[:, 0], y + to[:, 1]).shift
    back_px = np.hypot(*(m.shift + back).T)
    gap = neighbor_gap(np.where(m.ratio[:, None] > 0, m.shift, np.nan), rows, cols)
    true = pair.true_shift(x, y)
    keep = ok[y, x] & np.isfinite(true).all(1)
    x, y, to = x[keep], y[keep], to[keep]
    size = round(BLOCK_M / PX)
    wide = around_field(m.shift, m.ratio, rows, cols, np.flatnonzero(keep))
    return Table(
        x=x, y=y, area=np.full(len(x), name),
        block=np.array([f"{name}/{r}/{c}" for r, c in zip(y // size, x // size)], dtype=str),
        shift=m.shift[keep], true=true[keep],
        error_m=(m.shift[keep] - true[keep] - plane_at(plane, x, y)) * PX,
        ratio=m.ratio[keep], back_px=back_px[keep], neighbor_px=gap[keep],
        patch_a=cut(pair.a, x, y), patch_b=cut(pair.b, x + to[:, 0], y + to[:, 1]),
        score_map=(m.score_map[keep] * 127).round().astype(np.int8),
        wide=wide.astype(np.float16), wide_signs=wide_signs(wide),
    )


def build(area: Area, years: tuple[int, int], versions: int, deform_share: float, seed: int,
          slide_share: float = 0.0) -> Table:
    deformed, sliding = round(versions * deform_share), round(versions * slide_share)
    share = lambda n: f"{100 * n / versions:g}"  # of the versions really made that way, whatever share was asked for
    folder = TABLES / f"{slug(area)}_{years[0]}-{years[1]}_v{versions}_d{share(deformed)}_l{share(sliding)}_s{seed}"
    names = [f.name for f in fields(Table)]
    if (folder / "done.json").exists():
        return Table(**{n: np.load(folder / f"{n}.npy", mmap_mode="r" if n in BIG else None) for n in names})
    a, b, ok = load_area(area, years[0]), load_area(area, years[1]), still_ground(area)
    x, y = grid_points(a.shape)
    m = match(a, b, x, y)
    use = ok[y, x] & (m.ratio > 1.5)
    plane = fit_plane(x[use], y[use], m.shift[use])
    parts = []
    for v in range(versions):
        slides = versions // 4 <= v < versions // 4 + sliding  # overlaps half of the deformed versions
        key = np.random.SeedSequence([seed, AREAS.index(area), years[0], v]).generate_state(1)[0]
        parts.append(measure(add_shift(a, b, int(key), v < deformed, slides), ok, plane, area.name))
    folder.mkdir(parents=True, exist_ok=True)
    whole = {n: np.concatenate([getattr(t, n) for t in parts]) for n in names}
    for n, values in whole.items():
        np.save(folder / f"{n}.npy", values)
    (folder / "done.json").write_text(json.dumps(dict(rows=len(whole["x"]), plane_px=plane.round(3).tolist())))
    return Table(**whole)
