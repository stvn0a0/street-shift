"""How far the ground jumped across a fault. After an earthquake nothing nearby stayed still, so two patches are compared
with each other: one on each side. Pairs on the same side, which should show no jump, check the error bars."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import box as square
from shapely import distance, intersects, linestrings, multilinestrings, points

from streetshift.areas import Area
from streetshift.bars import MAX_BAR_M, PROMISE
from streetshift.dataset import HALF, Table
from streetshift.fetch import PX
from streetshift.nearby import WIDTHS
from streetshift.pairs import LIMIT

AREA = Area("Ridgecrest", -117.5919, 35.7556, "quake", (8000, 10000))  # around the largest slips
YEARS = 2018, 2020
TRACE = Path("data/quake/rupturetrace_v4.kml")
STEP_M, APART_M, CLEAR_M = 200, 400, 600  # between places; between the patches of a pair; same-side pairs from any rupture
WIDEST, FEWEST = 6.0, 100
LONG_M = 100  # a place needs a piece of rupture at least this long


@dataclass
class Trace:
    main: list[np.ndarray]  # the main rupture, meters east and north
    every: list[np.ndarray]  # all mapped ruptures


@dataclass
class Jump:
    moved_m: np.ndarray  # (N, 2) meters east and south: the first patch's movement minus the second's
    bars: np.ndarray  # (N, 2) half-widths in meters
    usable: np.ndarray  # (N, 2) False: a patch is blank, or shifted further than the tool can follow

    @property
    def answered(self) -> np.ndarray:
        return self.usable & (self.bars <= MAX_BAR_M)


@dataclass
class Width:
    width: float | None  # None: no width up to 6 keeps the promise
    ways: tuple[bool, bool]  # whether east-west and north-south may answer at all
    share: tuple[float, float]
    pairs: tuple[int, int]


def read_trace(path: Path = TRACE) -> Trace:
    to_utm, ns = Transformer.from_crs(4326, 26911, always_xy=True), {"k": "http://www.opengis.net/kml/2.2"}
    main, every = [], []
    for mark in ET.parse(path).getroot().iterfind(".//k:Placemark", ns):
        says = {d.get("name"): d.text for d in mark.iterfind(".//k:SimpleData", ns)}
        for c in mark.iterfind(".//k:LineString/k:coordinates", ns):
            deg = np.array([[float(v) for v in p.split(",")[:2]] for p in c.text.split()])
            line = np.stack(to_utm.transform(*deg.T), 1)
            every.append(line)
            if says["Strand"] == "1" and says["SlipSense"] == "1":  # the main strand, slipping sideways to the right
                main.append(line)
    return Trace(main, every)


def _length(line: np.ndarray) -> float:
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def places(trace: Trace, step_m: float = STEP_M, box=None) -> tuple[np.ndarray, np.ndarray]:
    """A point on the main rupture every step_m, and the direction straight across it, from the west side to the east side."""
    lines = [m for m in trace.main if _length(m) >= LONG_M]
    if box:
        lines = [m for m in lines if ((m >= box[:2]) & (m <= box[2:])).all(1).any()]
    dots = np.concatenate([m[0] + (m[-1] - m[0]) * np.linspace(0, 1, max(2, int(_length(m) / 10)))[:, None] for m in lines])
    middle = dots.mean(0)
    along = np.linalg.svd(dots - middle, full_matrices=False)[2][0]
    across = np.array([along[1], -along[0]])
    across *= np.sign(across[0])
    ends, found = [((m - middle) @ along) for m in lines], []
    for s in np.arange(np.floor(min(e.min() for e in ends) / step_m), max(e.max() for e in ends) / step_m + 1) * step_m:
        for m, e in sorted(zip(lines, ends), key=lambda two: -_length(two[0])):
            k = np.flatnonzero((np.minimum(e[:-1], e[1:]) <= s) & (np.maximum(e[:-1], e[1:]) > s))
            if len(k):
                i = k[0]
                found.append(m[i] + (m[i + 1] - m[i]) * (s - e[i]) / (e[i + 1] - e[i]))
                break
    xy = np.array(found).reshape(-1, 2)
    return (xy[((xy >= box[:2]) & (xy <= box[2:])).all(1)] if box else xy), across


def across_pairs(xy: np.ndarray, across: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return xy - across * APART_M / 2, xy + across * APART_M / 2


def split_places(trace: Trace, xy: np.ndarray, across: np.ndarray) -> np.ndarray:
    """Places where a second mapped rupture crosses between the two patches, or any mapped rupture crosses a patch."""
    a, b = across_pairs(xy, across)
    lines, half = np.array([linestrings(m) for m in trace.every]), HALF * PX
    between = intersects(linestrings(np.stack([a, b], 1))[:, None], lines).sum(1)
    cut = [intersects(square(*(p - half).T, *(p + half).T)[:, None], lines).any(1) for p in (a, b)]
    return (between > 1) | cut[0] | cut[1]


def far_enough(trace: Trace, xy: np.ndarray, meters: float) -> np.ndarray:
    return distance(points(xy), multilinestrings([linestrings(m) for m in trace.every])) >= meters


def same_side_pairs(trace: Trace, across: np.ndarray, box) -> tuple[np.ndarray, np.ndarray]:
    """Pairs laid out like the ones across the fault, every 400 m, but with no mapped rupture near them or between them."""
    x, y = np.meshgrid(np.arange(box[0], box[2], APART_M), np.arange(box[1], box[3], APART_M))
    a = np.stack([x.ravel(), y.ravel()], 1).astype(float)
    b = a + across * APART_M
    inside = ((b >= box[:2]) & (b <= box[2:])).all(1)
    ok = inside & far_enough(trace, a, CLEAR_M) & far_enough(trace, b, CLEAR_M)  # 600 m from both ends: nothing fits between
    return a[ok], b[ok]


def same_flight(maps: list[np.ndarray], a_px: np.ndarray, b_px: np.ndarray) -> np.ndarray:
    """Whether, in each photo, both patches lie wholly on one and the same flight. Places are (x, y) pixels."""
    ok = np.ones(len(a_px), bool)
    for m in maps:
        for i, two in enumerate(zip(np.rint(a_px).astype(int), np.rint(b_px).astype(int))):
            seen = {int(v) for x, y in two for v in np.unique(m[max(y - HALF, 0) : y + HALF, max(x - HALF, 0) : x + HALF])}
            ok[i] &= len(seen) == 1 and 0 not in seen
    return ok


def jumps(a: Table, b: Table, rule, width: float) -> Jump:
    bars = np.hypot(rule.bars(a), rule.bars(b)) * width
    fine = [(np.abs(t.shift) <= LIMIT).all(1) & ~t.blank for t in (a, b)]
    return Jump(a.error_m - b.error_m, bars, np.repeat((fine[0] & fine[1])[:, None], 2, 1))


def width_from_pairs(pairs: Jump, usual: float) -> Width:
    """The narrowest width, from the usual one up to 6, at which 90% of the same-side answers are right in each direction.

    pairs holds the bars at the usual width. A direction with under 100 answered pairs can't be checked, so it may not answer.
    """
    ways, share, count = (False, False), (np.nan, np.nan), (0, 0)
    for width in WIDTHS[(WIDTHS >= usual - 1e-9) & (WIDTHS <= WIDEST + 1e-9)]:
        bars = pairs.bars * width / usual
        said = pairs.usable & (bars <= MAX_BAR_M)
        right = np.abs(pairs.moved_m) <= bars
        count = tuple(int(n) for n in said.sum(0))
        share = tuple(float(right[said[:, k], k].mean()) if count[k] else np.nan for k in (0, 1))
        ways = tuple(n >= FEWEST for n in count)
        if any(ways) and all(s >= PROMISE for s, w in zip(share, ways) if w):
            return Width(float(width), ways, share, count)
    return Width(None, ways, share, count)


def to_pixels(xy: np.ndarray, west: float, north: float) -> np.ndarray:
    return np.stack([(xy[:, 0] - west) / PX, (north - xy[:, 1]) / PX], 1)
