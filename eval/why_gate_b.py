"""Why did gate B miss? Looks only at areas used before the repair. python -m eval.why_gate_b"""

import json

import numpy as np

from eval.set_bars import CHOICE, fitted_rules, mixed_table
from streetshift.areas import AREAS
from streetshift.bars import MAX_BAR_M, answer, inside
from streetshift.dataset import STEP
from streetshift.fetch import PX
from streetshift.pairs import LIMIT

STEP_M = STEP * PX  # 38 m between patches
WINDOWS = {"1 km": 13, "580 m": 7, "270 m": 3}  # patches each way


def places(t, use):
    """Each place's own error: the middle one over the eight made-up versions, on a grid. NaN where it never answered."""
    col, row = ((v.astype(int) - v.min()) // STEP for v in (t.x, t.y))
    grid, key = np.full((row.max() + 1, col.max() + 1, 2), np.nan), row * (col.max() + 1) + col
    order = np.argsort(key[use], kind="stable")
    found, start = np.unique(key[use][order], return_index=True)
    for k, errors in zip(found, np.split(t.error_m[use][order], start[1:])):
        grid[k // grid.shape[1], k % grid.shape[1]] = np.median(errors, axis=0)
    return grid, row, col


def shared(grid, reach):
    """The middle error of the places around each one, leaving out itself and the patches that overlap it."""
    out, (rows, cols, _) = np.full_like(grid, np.nan), grid.shape
    for r in range(rows):
        for c in range(cols):
            top, left = max(0, r - reach), max(0, c - reach)
            near = grid[top : r + reach + 1, left : c + reach + 1].copy()
            near[max(0, r - 1 - top) : r + 2 - top, max(0, c - 1 - left) : c + 2 - left] = np.nan
            near = near.reshape(-1, 2)
            near = near[np.isfinite(near[:, 0])]
            if len(near) >= 5:
                out[r, c] = np.median(near, axis=0)
    return out


def alike(field, steps):
    """How much the errors of places this far apart, along a row or a column, go together (1 = the same)."""
    pairs = np.concatenate([np.stack([field[steps:].ravel(), field[:-steps].ravel()], 1),
                            np.stack([field[:, steps:].ravel(), field[:, :-steps].ravel()], 1)])
    pairs = pairs[np.isfinite(pairs).all(1)]
    return np.corrcoef(pairs.T)[0, 1]


def left_out(kind, settings, bars):
    """Set the bars on 12 areas and score the 13th, for each in turn."""
    def one(area, setting):
        base, error, total = area
        b = kind(base, setting)
        ok = (b <= MAX_BAR_M).all(1)
        return (error[ok] <= b[ok]).all(1).mean() if ok.any() else np.nan, ok.sum() / total

    table = np.array([[one(area, s) for area in bars] for s in settings])
    rows = []
    for i in range(len(bars)):
        others = np.delete(table[:, :, 0], i, axis=1).mean(1)
        rows.append(table[np.flatnonzero(others >= 0.9)[0], i])
    return np.array(rows)


if __name__ == "__main__":
    rules, _ = fitted_rules()
    choice = json.loads(CHOICE.read_text())
    rule, scale, bars, names = rules[choice["rule"]], choice["scales"][choice["rule"]], [], []
    print("Share of answers inside, as scored and after taking away the error shared with the places around")
    for area in (a for a in AREAS if a.split != "spare"):
        t = mixed_table(area.name)
        ok = (np.abs(t.shift) <= LIMIT).all(1) & ~t.blank
        bars.append((rules["logistic"].bars(t)[ok], np.abs(t.error_m[ok]), len(t)))
        names.append(area.name)
        a = answer(t, rule, scale)
        grid, row, col = places(t, a.answered)
        line = f"{inside(t, a)[a.answered].mean():.1%}"
        for title, reach in WINDOWS.items():
            around = shared(grid, reach)[row, col]
            known = a.answered & np.isfinite(around[:, 0])
            line += f" | {title} {(np.abs(t.error_m - around) <= a.bars).all(1)[known].mean():.1%}"
        spread = np.nanstd(grid, axis=(0, 1))
        far = ", ".join(f"{alike(grid[..., 0], s):.2f} at {s * STEP_M:.0f} m" for s in (2, 4, 8, 16, 26))
        print(f"  {area.name:24s} {area.split:9s} {line} | spread of place errors {spread[0]:.2f} m east-west, {spread[1]:.2f} m north-south"
              f" | east-west errors alike: {far}", flush=True)

    print("\nRepairs tried by leaving out one area at a time (logistic)")
    tries = {"one scale for everything": (lambda b, s: b * s, np.arange(100, 401) / 100),
             "a fixed amount for the shared error added": (lambda b, f: np.hypot(1.1 * b, [f, f / 4]), np.arange(0, 1.5, 0.01))}
    for title, (kind, settings) in tries.items():
        r = left_out(kind, settings, bars)
        print(f"  {title}: inside {r[:, 0].mean():.1%}, answers {r[:, 1].mean():.0%}, areas under 80% {np.sum(r[:, 0] < 0.8)} of 13")
        print("    " + ", ".join(f"{n} {i:.0%} of {s:.0%}" for n, (i, s) in zip(names, r)))
