"""Do the C++ and Python matchers give the same answers? python -m eval.agree"""

import time

import numpy as np
import torch

from streetshift import fast, match
from streetshift.areas import AREAS
from streetshift.dataset import grid_points
from streetshift.fetch import load_area

LIMIT_PX, NEEDED, TIE = 0.05, 0.999, 1.01


def compare(a, b, xs, ys) -> dict:
    """Patches agree when both directions are within 0.05 pixel."""
    p, c = match.match(a, b, xs, ys), fast.match(a, b, xs, ys)
    gap = np.abs(p.shift - c.shift).max(1)
    off = np.flatnonzero(gap > LIMIT_PX)
    same = np.setdiff1d(np.arange(len(gap)), off)
    return dict(patches=len(gap), agree=1 - len(off) / len(gap), largest_gap=float(gap[same].max(initial=0)),
                ratio_gap=float(np.abs(c.ratio / np.maximum(p.ratio, 1e-9) - 1)[same][p.ratio[same] > 0].max(initial=0)),
                map_gap=float(np.abs(p.score_map - c.score_map)[same].max(initial=0)),
                exceptions=[dict(x=int(xs[i]), y=int(ys[i]), python=p.shift[i].round(3).tolist(), cpp=c.shift[i].round(3).tolist(),
                                 ratio=round(float(p.ratio[i]), 5)) for i in off])


if __name__ == "__main__":
    passed = True
    for name in ("Laguna Beach hills", "Ventura hills"):
        area = next(a for a in AREAS if a.name == name)
        a, b = load_area(area, 2022), load_area(area, 2024)
        x, y = grid_points(a.shape)
        r = compare(a, b, x, y)
        passed &= r["agree"] >= NEEDED and all(e["ratio"] < TIE for e in r["exceptions"])
        print(f"{name}: {r['patches']} patches, {r['agree']:.3%} within {LIMIT_PX} pixel, largest gap among those "
              f"{r['largest_gap']:.4f} pixel, ratio within {r['ratio_gap']:.2%}, score map within {r['map_gap']:.5f}")
        for e in r["exceptions"]:
            print("  ", e)
    print("PASS" if passed else "MISS")

    for title, run in (("C++, 1 thread", lambda: fast.match(a, b, x, y, threads=1)),
                       (f"C++, {fast.THREADS} threads", lambda: fast.match(a, b, x, y)),
                       (f"PyTorch, {'graphics card' if torch.cuda.is_available() else 'processor'}", lambda: match.match(a, b, x, y))):
        start = time.perf_counter()
        run()
        print(f"{title}: {(time.perf_counter() - start):.2f} s for {len(x)} patches")
