"""The C++ matcher behind the same function as match.py."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from core.build import library
from streetshift.match import SEARCH, WINDOW, Matches

THREADS = 8
SIDE = 2 * SEARCH + 1


def match(a: np.ndarray, b: np.ndarray, xs, ys, threads: int = THREADS) -> Matches:
    xs, ys = np.asarray(xs).astype(np.int32), np.asarray(ys).astype(np.int32)
    half, (h, w) = WINDOW // 2, a.shape
    if a.shape != b.shape:
        raise ValueError("photos differ in size")
    if len(xs) and (min(xs.min(), ys.min()) < half or xs.max() > w - half or ys.max() > h - half):
        raise ValueError("patch reaches outside the photo")
    # A mirrored border of one pixel gives the photo's outermost pixels no edge, as in match.py.
    a, b = (np.ascontiguousarray(np.pad(p, 1, mode="reflect"), np.float32) for p in (a, b))
    left, top = xs - half, ys - half  # the border moved everything by one, and each cut starts one pixel early
    out = np.empty((len(xs), 3 + SIDE * SIDE), np.float32)

    def part(rows: range) -> None:
        s, n = rows.start, len(rows)
        library().street_match(a.ctypes.data, b.ctypes.data, a.shape[1], left[s:].ctypes.data, top[s:].ctypes.data, n,
                               out[s:].ctypes.data)

    size = 64
    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(part, [range(s, min(s + size, len(xs))) for s in range(0, len(xs), size)]))
    return Matches(out[:, :2].astype(float), out[:, 2].astype(float), out[:, 3:].reshape(-1, SIDE, SIDE))
