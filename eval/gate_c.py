"""Gate C: do the north-south answers hold on the real slide, against the city's survey markers?

Rehearsal on the opened half: python -m eval.gate_c opened
The final score on the sealed half, once, from the tagged commit: python -m eval.gate_c sealed
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from eval.gate_b2 import CHOICE, load
from streetshift.dataset import Table
from streetshift.layout import photo, real_layout
from streetshift.nearby import rows
from streetshift.slide import Each, answer_each, measure_at, measure_grid
from streetshift.survey import OPENED_THE_SEAL, allow_sealed, markers

MOVED_M, HALF, FEWEST, RIGHT, MIDDLE_M = 1.0, 0.5, 10, 0.80, 1.0
SOUTH, EAST = 1, 0


@dataclass
class ResultC:
    moving: int
    answered: int
    right: float
    middle_error: float
    verdict: str


def score(truth_m: np.ndarray, each: Each, ways=(SOUTH,)) -> ResultC:
    """Only markers that moved over 1 m in total count. With two directions, both must be answered and both must be right."""
    ways = list(ways)
    moving = np.hypot(*truth_m.T) > MOVED_M
    ok = moving & each.answered[:, ways].all(1)
    off = np.abs(each.moved_m - truth_m)[ok][:, ways]
    n, right = int(ok.sum()), float((off <= each.bars[ok][:, ways]).all(1).mean()) if ok.any() else float("nan")
    middle = float(np.median(np.hypot.reduce(off, axis=1))) if ok.any() else float("nan")
    if n < FEWEST or n < HALF * moving.sum():
        verdict = "TOO FEW TO JUDGE"
    else:
        verdict = "PASS" if right >= RIGHT and round(middle, 9) <= MIDDLE_M else "MISS"
    return ResultC(int(moving.sum()), n, right, middle, verdict)


def should_stop(r: ResultC) -> bool:
    """The rehearsal's rule for asking before the sealed markers are touched."""
    return bool(r.answered < HALF * r.moving or not r.right >= RIGHT)


@dataclass
class Slide:
    a: np.ndarray
    b: np.ndarray
    layout: object
    ground: Table  # still ground around the slide
    inside: Table  # the grid over the moving area
    rule: object
    usual: float


def measure() -> Slide:
    a, b, layout, (rule, usual) = photo(2022), photo(2024), real_layout(), load(CHOICE)
    t = measure_grid(a, b)
    inside, still = layout.sort(t.x, t.y)
    return Slide(a, b, layout, rows(t, still), rows(t, inside), rule, usual)


def say(name: str, r: ResultC, vote: str = "") -> None:
    print(f"  {name:34s} moved over 1 m {r.moving:2d} | answered {r.answered:2d} | right {r.right:.0%} | middle error {r.middle_error:.2f} m {vote}")


def main(which: str) -> ResultC:
    commit = allow_sealed() if which == "sealed" else None
    s = measure()  # everything about the photos is settled before any marker is read
    if commit:
        seal = Path(OPENED_THE_SEAL)
        seal.parent.mkdir(parents=True, exist_ok=True)
        seal.write_text(json.dumps(dict(commit=commit)))
    m = markers(which)
    each = answer_each(measure_at(s.a, s.b, m.x, m.y, s.layout.land(m.x, m.y)), s.ground, s.rule, s.usual)
    field = answer_each(s.inside, s.ground, s.rule, s.usual)
    r = score(m.moved_m, each)
    print(f"{len(m.x)} {which} markers in {len(np.unique(m.cell))} cells" + (f", commit {commit}" if commit else ""))
    print(f"still ground: {len(s.ground)} places, width {each.width or float('nan'):.1f} {each.reason}")
    print(f"the slide: north-south answered at {field.answered[:, SOUTH].mean():.0%} of {len(s.inside)} places\n")
    say("north-south", r, f"| {r.verdict}")
    print("\nNo vote")
    say("both directions, the first plan", (both := score(m.moved_m, each, (EAST, SOUTH))), f"| {both.verdict}")
    say("east-west", score(m.moved_m, each, (EAST,)))
    rough = Each(each.moved_m, each.bars, np.repeat(((each.bars[:, EAST] <= 3) & np.isfinite(each.bars[:, EAST]))[:, None], 2, 1), each.width)
    say("east-west, bars up to 3 m", score(m.moved_m, rough, (EAST,)))
    middle = float(np.median(field.moved_m[field.answered[:, SOUTH], SOUTH]))
    guess = Each(np.tile([0.0, middle], (len(m.x), 1)), each.bars, each.answered, each.width)
    say(f"guess {middle:.1f} m south everywhere", score(m.moved_m, guess))
    say("guess that nothing moved", score(m.moved_m, Each(np.zeros_like(each.moved_m), each.bars, each.answered, each.width)))
    counted = (np.hypot(*m.moved_m.T) > MOVED_M) & each.answered[:, SOUTH]
    good = np.abs(each.moved_m - m.moved_m)[:, SOUTH] <= each.bars[:, SOUTH]
    by_cell = sorted((f"{good[counted & (m.cell == c)].sum()} of {(counted & (m.cell == c)).sum()}" for c in np.unique(m.cell[counted])), reverse=True)
    print(f"\nRight, cell by cell (400 m, in no order of place): {', '.join(by_cell)}")
    if counted.any():
        off = (each.moved_m - m.moved_m)[counted, SOUTH]
        print(f"north-south bars {np.min(each.bars[counted, SOUTH]):.2f} to {np.max(each.bars[counted, SOUTH]):.2f} m each way, middle"
              f" {np.median(each.bars[counted, SOUTH]):.2f} | steady error {np.median(off):+.2f} m (plus is too far south)")
    if which == "opened":
        print("\nSTOP AND ASK" if should_stop(r) else "\nGo on")
    else:
        Path("runs/gate-c-sealed.json").write_text(json.dumps(dict(commit=commit, survey=m.moved_m.tolist(), photo=each.moved_m.tolist(),
            bars=[[None if not np.isfinite(v) else v for v in b] for b in each.bars.tolist()], answered=each.answered.tolist(), cell=m.cell.tolist())))
    return r


if __name__ == "__main__":
    main(sys.argv[1])
