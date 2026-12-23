"""What the page shows: a map of answers, photo patches with their numbers, and the totals. Nothing here opens a sealed marker."""

import re

import numpy as np

from streetshift import fast
from streetshift.bars import reasons
from streetshift.dataset import Table, join
from streetshift.fetch import PX
from streetshift.match import STEP
from streetshift.nearby import rows
from streetshift.pairs import LIMIT
from streetshift.slide import Each, answer_each, measure_grid

EAST, SOUTH = 0, 1
CUT = 130  # what the browser's matcher takes
ROUGH_M = 3.0  # east-west is shown as "rough" up to this bar
STATES = {"too little to see here": "blank", "two positions score almost the same": "alike", "neighbors disagree": "neighbors",
          "the model isn't confident here": "unsure"}


def fine_grid(a: np.ndarray, b: np.ndarray, layout) -> Table:
    """The frozen grid and three copies of it moved by half a step, so a place every 32 pixels (19.2 m), inside the slide."""
    parts = []
    for down in (0, STEP // 2):
        for right in (0, STEP // 2):
            t = measure_grid(a[down:, right:], b[down:, right:])
            t.x, t.y = t.x + right, t.y + down
            parts.append(rows(t, layout.sort(t.x, t.y)[0]))
    return join(parts)


def why(t: Table, each: Each, ground: Table) -> list[str]:
    """One word per place: "answer" if its north-south movement is given, or else what stands in the way."""
    far = (np.abs(t.shift) > LIMIT).any(1) & ~t.blank
    return ["answer" if ok else "far" if beyond else STATES[r]
            for ok, beyond, r in zip(each.answered[:, SOUTH], far, reasons(t, ground))]


def map_cells(a: np.ndarray, b: np.ndarray, layout, ground: Table, rule, usual: float) -> dict:
    t = fine_grid(a, b, layout)
    each = answer_each(t, ground, rule, usual)
    rough = (each.bars[:, EAST] <= ROUGH_M) & (np.abs(t.shift) <= LIMIT).all(1) & ~t.blank
    given = lambda values, ok: [round(float(v), 2) if k else None for v, k in zip(values, ok)]
    south, state = each.answered[:, SOUTH], why(t, each, ground)
    return dict(x=t.x.tolist(), y=t.y.tolist(), state=state,
                south=given(each.moved_m[:, SOUTH], south), south_bar=given(each.bars[:, SOUTH], south),
                east=given(each.moved_m[:, EAST], rough), east_bar=given(each.bars[:, EAST], rough))


def patch_entry(a: np.ndarray, b: np.ndarray, t: Table, each: Each, i: int, kind: str, truth=None, numbers: bool = True,
                state: str | None = None) -> tuple[dict, bytes]:
    """One example for the first screen: its numbers, and both photo patches one after the other. It never says where it is."""
    x, y, half = int(t.x[i]), int(t.y[i]), CUT // 2
    cuts = [np.clip(np.rint(p[y - half : y + half, x - half : x + half]), 0, 255).astype(np.uint8) for p in (a, b)]
    raw = fast.match(cuts[0].astype(np.float32), cuts[1].astype(np.float32), [half], [half]).shift[0]  # what the browser will find
    offset = t.shift[i] * PX - each.moved_m[i]
    south, answered = float(raw[SOUTH] * PX - offset[SOUTH]), bool(each.answered[i, SOUTH])
    entry = dict(kind=kind, raw=[round(float(v), 4) for v in raw], offset=[round(float(v), 3) for v in offset], answered=answered,
                 south=round(south, 2) if answered else None, bar=round(float(each.bars[i, SOUTH]), 2) if answered else None)
    if state:
        entry["state"] = state
    if truth is not None:
        entry["inside"] = bool(abs(south - truth[SOUTH]) <= each.bars[i, SOUTH]) if answered else None
        if numbers:
            entry["truth"] = round(float(truth[SOUTH]), 1)
    return entry, b"".join(c.tobytes() for c in cuts)


def reads_right(entry: dict) -> bool:
    """Whether the rounded numbers a visitor sees lead to the same verdict as the exact ones."""
    if entry.get("truth") is None or entry["south"] is None:
        return True
    off = abs(round(round(entry["south"], 1) - round(entry["truth"], 1), 1))
    return (off <= round(entry["bar"], 1)) == entry["inside"]


def shares_of_bar(off_m, bars_m) -> list[float]:
    """Each error as a share of its own bar, sorted. The bar itself stays out: beside it, a reading could be worked out."""
    return sorted(round(float(o / b), 2) for o, b in zip(off_m, bars_m))


def totals(text: str) -> dict:
    """The published totals of the test on the sealed markers, from its saved printout."""
    first = re.search(r"^(\d+) markers", text, re.M)
    r = re.search(r"^  north-south +moved over 1 m +(\d+) \| answered +(\d+) \| right (\d+) of \d+, .*middle error ([\d.]+) m", text, re.M)
    return dict(markers=int(first[1]), moving=int(r[1]), answered=int(r[2]), right=int(r[3]), middle_error=float(r[4]))


def pick(kinds: list[str], wrong: list[bool], dropped: set[int] = frozenset()) -> list[int]:
    """22 of the candidates, in the order they are shown: 8 survey points, 8 refused, 6 with a known shift of which 3 are wrong.

    A survey point the tool got wrong is always kept, unless it was dropped by hand.
    """
    of = lambda kind, bad=None: [i for i in range(len(kinds)) if i not in dropped and kinds[i] == kind and bad in (None, wrong[i])]
    missed = of("survey", True)
    survey = of("survey", False)[: 8 - len(missed)]
    survey[3:3] = missed  # not first, not last
    shifts = [i for two in zip(of("known shift", False)[:3], of("known shift", True)[:3]) for i in two]
    refused, out = of("refused")[:8], []
    for k in range(8):
        out += survey[k : k + 1] + refused[k : k + 1] + shifts[k : k + 1]
    return out
