"""After gate B2, not a test: how much still ground, on which sides, does the check need? python -m eval.looks.which_sides

The 12 new hills and the frozen rule, keeping only part of the still ground.
"""

import numpy as np

from eval.gate_b2 import CHOICE, load
from eval.set_bars import mixed_table
from streetshift.areas import AREAS
from streetshift.bars import answer, inside
from streetshift.dataset import join, plane_terms
from streetshift.fetch import PX, SIDE
from streetshift.nearby import RING_M, level, nearby_scale, rows, shares, split_ground, WIDTHS

rule, usual = load(CHOICE)
hills = [join([mixed_table(a.name)]) for a in AREAS if a.split == "new"]


def nearest(t, side, n):
    """The n places of a side nearest the north edge: a worst case, bunched together."""
    place = t.y.astype(int) * 10_000 + t.x
    return side & np.isin(place, np.unique(place[side])[:n])


def nearest_random(t, side, n):
    place = t.y.astype(int) * 10_000 + t.x
    return side & np.isin(place, np.random.default_rng(0).permutation(np.unique(place[side]))[:n])


def score(name, keep):
    right, share, off, reach = [], [], [], []
    for t in hills:
        east, south = (t.x - SIDE / 2) * PX, (t.y - SIDE / 2) * PX
        middle, ring = split_ground(t)
        ring = ring & keep(t, ring & (south < -RING_M), ring & (east < -RING_M), ring & (east > RING_M))
        flat = level(t, ring)
        use, far = plane_terms(t.x[ring], t.y[ring]), plane_terms(t.x[middle], t.y[middle])
        reach.append(np.sqrt(np.einsum("ij,jk,ik->i", far, np.linalg.pinv(use.T @ use / len(use)), far).max()))
        r, n = shares(rows(flat, ring), rule).T
        fine = np.flatnonzero((r >= 0.9) & (n >= 100))
        square = rows(flat, middle)
        off.append(np.abs(np.median((level(t, split_ground(t)[1]).error_m - flat.error_m)[middle], axis=0)).max())
        if len(fine):
            a = answer(square, rule, max(usual, float(WIDTHS[fine[0]])))
            right.append(inside(square, a)[a.answered].mean()); share.append(a.answered.mean())
    print(f"{name:44s} right {np.mean(right):.1%} | answers {sum(share) / 12:.1%} | hills at 80% or more {np.sum(np.array(right) >= .8)} of 12"
          f" | middle pushed off by {np.median(off):.2f} m | stretch {np.min(reach):.1f} to {np.max(reach):.1f}", flush=True)


score("three sides, as tested", lambda t, n, w, e: n | w | e)
score("north only", lambda t, n, w, e: n)
score("west only", lambda t, n, w, e: w)
score("east only", lambda t, n, w, e: e)
score("north and west", lambda t, n, w, e: n | w)
score("north and east", lambda t, n, w, e: n | e)
score("west and east", lambda t, n, w, e: w | e)
for k in (100, 150, 250, 400, 550):
    score(f"north, and {k} places bunched in the west", lambda t, n, w, e: n | nearest(t, w & ~n, k))
    score(f"{k} bunched in the west and {k} in the east", lambda t, n, w, e: nearest(t, w, k) | nearest(t, e, k))
    score(f"{k} places spread over all three sides", lambda t, n, w, e: nearest_random(t, n | w | e, k))
for m in (900, 1000, 1150, 1300):
    score(f"three sides, only within {m} m of the middle", lambda t, n, w, e: np.maximum(np.abs(t.x - SIDE / 2), np.abs(t.y - SIDE / 2)) * PX < m)
    score(f"north and the northern part of the west, to {m - 850} m", lambda t, n, w, e: n | (w & ((t.y - SIDE / 2) * PX < m - 1500)))
