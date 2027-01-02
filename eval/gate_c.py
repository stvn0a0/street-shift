"""Gate C: do the north-south answers hold on the real slide, against the city's survey markers?

Rehearsal on the opened half: python -m eval.gate_c opened
The final score on the sealed half, once, from the tagged commit: python -m eval.gate_c sealed
Print that score again from the saved answers, reading no marker: python -m eval.gate_c again
"""

import hashlib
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
from streetshift.survey import RESULT, SURVEY, Markers, allow_sealed, markers

MOVED_M, HALF, FEWEST, RIGHT, MIDDLE_M = 1.0, 0.5, 10, 0.80, 1.0
SOUTH, EAST = 1, 0
FEW = 3  # below this, a middle or a share would give away a single marker
INPUTS = ("data/slide/g2022.npy", "data/slide/g2024.npy", "data/slide/dem.npy", "data/slide/cgs10.geojson", "data/outline/rpv0.geojson",
          "data/outline/rpv1.geojson", "data/outline/rpv2.geojson", str(SURVEY), str(CHOICE))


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
    head = f"  {name:36s} moved over 1 m {r.moving:2d} | answered {r.answered:2d} | "
    if r.answered < FEW:
        print(f"{head}under {FEW} answers, no details {vote}")
    else:
        print(f"{head}right {round(r.right * r.answered)} of {r.answered}, {r.right:.0%} | middle error {r.middle_error:.3f} m {vote}")


def leftovers(s: Slide) -> None:
    """If ground called still is really moving, it shows here."""
    flat = answer_each(s.ground, s.ground, s.rule, s.usual)
    west, north, east, south = s.inside.x.min(), s.inside.y.min(), s.inside.x.max(), s.inside.y.max()
    g, clear = s.ground, s.ground.ratio > 1.5
    for side, where in dict(north=g.y < north, east=g.x > east, west=g.x < west, south=g.y > south).items():
        if (where & clear).any():
            e, d = np.median(flat.moved_m[where & clear], axis=0)
            print(f"  still ground to the {side:5s} {(where & clear).sum():5d} clear places | leftover {e:+.2f} m east, {d:+.2f} m south")


def report(s: Slide, m: Markers, each: Each) -> ResultC:
    r = score(m.moved_m, each)
    field = answer_each(s.inside, s.ground, s.rule, s.usual)
    moving, ok = np.hypot(*m.moved_m.T) > MOVED_M, each.answered[:, SOUTH]
    off = each.moved_m - m.moved_m
    good = np.abs(off)[:, SOUTH] <= each.bars[:, SOUTH]
    print(f"{len(m.x)} markers in {len(np.unique(m.cell))} cells, {moving.sum()} moved over 1 m")
    print(f"still ground: {len(s.ground)} places, width {each.width or float('nan'):.1f} {each.reason}")
    leftovers(s)
    print(f"the slide: north-south answered at {field.answered[:, SOUTH].mean():.0%} of {len(s.inside)} places\n")
    say("north-south", r, f"| {r.verdict}")
    print("\nNo vote")
    both = score(m.moved_m, each, (EAST, SOUTH))
    say("both directions, the first plan", both, f"| {both.verdict}")
    say("east-west", score(m.moved_m, each, (EAST,)))
    near = np.isfinite(each.bars[:, EAST]) & (each.bars[:, EAST] <= 3)
    say("east-west, bars up to 3 m", score(m.moved_m, Each(each.moved_m, each.bars, np.stack([near, near], 1), each.width), (EAST,)))
    seen = field.moved_m[field.answered[:, SOUTH], SOUTH]
    for name, meters in (("the slide's middle", np.median(seen)), ("the middle where it moved over 1 m", np.median(seen[np.abs(seen) > MOVED_M])
                          if (np.abs(seen) > MOVED_M).any() else 0.0), ("nothing moved", 0.0)):
        print(f"  guess: {name}, {meters:.1f} m south")
        say("", score(m.moved_m, Each(np.tile([0.0, meters], (len(m.x), 1)), each.bars, each.answered, each.width)))
    counted, blank = moving & ok, ~np.isfinite(each.bars[:, SOUTH])
    print(f"\nNo answer for {(moving & ~ok).sum()} that moved: {(moving & blank).sum()} with nothing to see,"
          f" {(moving & ~ok & ~blank).sum()} with a bar over 1.5 m or a move over 9.6 m")
    if (~moving).any():
        print(f"Markers that moved under 1 m: {(~moving).sum()}, answered {(~moving & ok).sum()}, right {(~moving & ok & good).sum()}")
    by_cell = sorted((f"{(good & counted & (m.cell == c)).sum()} of {(counted & (m.cell == c)).sum()}" for c in np.unique(m.cell[counted])), reverse=True)
    print(f"Right, cell by cell (400 m, in no order of place): {', '.join(by_cell)}")
    if counted.sum() >= FEW:
        bars = each.bars[counted, SOUTH]
        print(f"north-south bars, middle {np.median(bars):.2f} m each way | steady error {np.median(off[counted, SOUTH]):+.2f} m (plus is too far south)")
    return r


def main(which: str) -> ResultC:
    commit = allow_sealed() if which == "sealed" else None
    s = measure()  # everything about the photos is settled before any marker is read
    if which == "again":
        k = json.loads(Path(RESULT).read_text())
        m = Markers(np.zeros(len(k["cell"])), np.zeros(len(k["cell"])), np.array(k["survey"]), np.array(k["cell"]))
        bars = np.array([[np.inf if v is None else v for v in b] for b in k["bars"]])
        return report(s, m, Each(np.array(k["photo"]), bars, np.array(k["answered"]), k["width"], k["reason"]))
    pinned = {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in INPUTS} if commit else {}
    m = markers(which)
    each = answer_each(measure_at(s.a, s.b, m.x, m.y, s.layout.land(m.x, m.y)), s.ground, s.rule, s.usual)
    if commit:  # saved before anything is scored or printed, in a folder git ignores
        bars = [[float(v) if np.isfinite(v) else None for v in b] for b in each.bars]
        Path(RESULT).write_text(json.dumps(dict(commit=commit, inputs=pinned, survey=m.moved_m.tolist(), photo=each.moved_m.tolist(), bars=bars,
                                                answered=each.answered.tolist(), cell=m.cell.tolist(), width=each.width, reason=each.reason)))
        print(f"commit {commit}")
    r = report(s, m, each)
    if which == "opened":
        print("\nSTOP AND ASK" if should_stop(r) else "\nGo on")
    return r


if __name__ == "__main__":
    if sys.argv[1:] not in (["opened"], ["sealed"], ["again"]):
        raise SystemExit(__doc__)
    main(sys.argv[1])
