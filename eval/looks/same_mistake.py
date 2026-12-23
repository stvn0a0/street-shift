"""One look, no vote: do two different matchers make the same mistake in the same place? python -m eval.looks.same_mistake

Real 2022 and 2024 photos of the 15 used hills, nothing added. Any shift left after the overall tilt is taken out is an error.
"""

import numpy as np

from eval.matchers import plain_correlation
from streetshift.areas import USED
from streetshift.dataset import fit_plane, grid_points, plane_at
from streetshift.fetch import PX, load_area
from streetshift.mask import still_ground
from streetshift.match import match

both = []
for area in USED:
    a, b, ok = load_area(area, 2022), load_area(area, 2024), still_ground(area)
    x, y = grid_points(a.shape)
    ours = match(a, b, x, y)
    clear = ok[y, x] & (ours.ratio > 1.5)
    x, y = x[clear], y[clear]
    errors = []
    for shift in (ours.shift[clear], plain_correlation(a, b, x, y)):
        errors.append((shift - plane_at(fit_plane(x, y, shift), x, y)) * PX)
    big = (np.hypot(*errors[0].T) > 1) & (np.hypot(*errors[0].T) < 5)
    same = np.hypot(*(errors[0] - errors[1]).T) < 0.3 * np.hypot(*errors[0].T)
    mixed = np.random.default_rng(0).permutation(np.flatnonzero(big))  # what chance alone gives: another place's error
    chance = np.hypot(*(errors[0][big] - errors[1][mixed]).T) < 0.3 * np.hypot(*errors[0][big].T)
    small = np.hypot(*errors[1].T) < 5
    east, south = (np.corrcoef(errors[0][small, k], errors[1][small, k])[0, 1] for k in (0, 1))
    print(f"{area.name:24s} clear patches {len(x):5d} | of {big.sum():4d} errors of 1 to 5 m, the other matcher makes the same one"
          f" {same[big].mean():4.0%} (by chance {chance.mean():4.0%}) | errors go together {east:.2f} east-west, {south:.2f} north-south", flush=True)
    both.append((same[big].sum(), big.sum()))
s, n = np.sum(both, 0)
print(f"All: {s} of {n} large errors ({s / n:.0%}) are the same in both. Average over hills {np.mean([i / j for i, j in both if j]):.0%}")
