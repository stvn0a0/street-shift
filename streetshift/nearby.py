"""Error bars that check themselves on still ground around the hillside, in the same two photos.

Ground near a landslide that hasn't moved shows how wrong the tool is here: any move it measures there is its own mistake.
"""

import dataclasses

import numpy as np

from streetshift.bars import PROMISE, answer
from streetshift.dataset import Table, fit_plane, plane_at, plane_terms, versions
from streetshift.fetch import PX, SIDE
from streetshift.rivals import signals

MIDDLE_M, RING_M = 750, 850  # half the square being judged, and where the still ground around it starts
MIN_STILL = 500  # fewer still patches than this can't judge a hill
MAX_STRETCH = 4.2  # see stretch(). Layouts up to 4.7 held on the 12 new hills and 5.7 failed (eval/looks/which_sides.py)
MIN_ANSWERED = 100  # nor can a share worked out from fewer answers than this
CLEAR = 1.5  # peak ratio above which a match is used to line the photos up
WIDTHS = np.arange(10, 151) / 10
FLOOR_M = 0.05
PLAIN = (6, 7)  # of the eight made-up versions, the two where nothing stretches or slides


class TwoWay:
    """The usual error east-west and north-south, each from the nine warning signs and their squares."""

    def terms(self, t: Table) -> np.ndarray:
        z = (np.clip(signals(t), self.low, self.high) - self.mean) / self.spread  # beyond anything seen: as the most extreme seen
        return np.concatenate([np.ones((len(z), 1)), z, z**2], 1)

    def fit(self, tables: list[Table]) -> "TwoWay":
        seen = [~t.blank for t in tables]
        signs = np.concatenate([signals(t)[k] for t, k in zip(tables, seen)])
        self.low, self.high = signs.min(0), signs.max(0)
        self.mean, self.spread = signs.mean(0), signs.std(0) + 1e-9
        left, right = 0, 0
        for t, k in zip(tables, seen):  # averages, so each hill weighs the same
            terms, size = self.terms(t)[k], np.log(np.abs(t.error_m[k]) + FLOOR_M)
            left, right = left + terms.T @ terms / len(terms), right + terms.T @ size / len(terms)
        self.weights = np.linalg.solve(left + 1e-9 * np.eye(len(left)), right)
        return self

    def bars(self, t: Table) -> np.ndarray:
        return np.where(t.blank[:, None], np.inf, np.exp((self.terms(t) @ self.weights).clip(-5, 5)))


@dataclasses.dataclass
class Ready:
    """Bars worked out once, to try many widths on."""

    sizes: np.ndarray

    def bars(self, t: Table) -> np.ndarray:
        return self.sizes


def rows(t: Table, keep: np.ndarray) -> Table:
    small = {f.name: getattr(t, f.name) for f in dataclasses.fields(t)}
    return Table(**{n: None if v is None or n in ("patch_a", "patch_b", "score_map", "wide") else v[keep] for n, v in small.items()})


def split_ground(t: Table) -> tuple[np.ndarray, np.ndarray]:
    """The square being judged, and the still ground around it. No ground to the south: the real slide has the sea there."""
    east, south = (t.x - SIDE / 2) * PX, (t.y - SIDE / 2) * PX
    far = np.maximum(np.abs(east), np.abs(south))
    return far <= MIDDLE_M, (far > RING_M) & (south <= RING_M) & np.isin(versions(t), PLAIN)


def level(t: Table, ring: np.ndarray) -> Table:
    """Take out the overall tilt between the photos as seen from the still ground alone. Where that can't be done, why_not says so."""
    use = ring & (t.ratio > CLEAR)
    if use.sum() < 3:
        return t
    tilt = fit_plane(t.x[use], t.y[use], t.error_m[use] / PX)
    return dataclasses.replace(t, error_m=t.error_m - plane_at(tilt, t.x, t.y) * PX)


def shares(t: Table, rule) -> np.ndarray:
    """For each width: the share of answers that are right (NaN if there are none), and how many answers there are."""
    ready, out = Ready(rule.bars(t)), []
    for width in WIDTHS:
        a = answer(t, ready, width)
        right = (np.abs(t.error_m) <= a.bars).all(1)[a.answered]
        out.append((right.mean() if len(right) else np.nan, len(right)))
    return np.array(out)


def stretch(still: Table, x=None, y=None) -> float:
    """How much an error on the still ground can grow when its tilt is carried to the places asked about (the
    corners of the square, unless told otherwise): about 2 with ground on three sides, about 11 with one."""
    reach = MIDDLE_M / PX
    if x is None:
        x, y = SIDE / 2 + reach * np.array([-1, -1, 1, 1]), SIDE / 2 + reach * np.array([-1, 1, -1, 1])
    places = plane_terms(x, y)
    terms = plane_terms(still.x, still.y)[~still.blank]
    inverse = np.linalg.pinv(terms.T @ terms / len(terms))
    return float(np.sqrt(np.einsum("ij,jk,ik->i", places, inverse, places).max()))


def why_not(still: Table, places=(None, None)) -> str | None:
    """Why this ground can't be used to judge the square, going only by where it is and which matches are clear."""
    if len(np.unique(np.stack([still.x, still.y], 1)[~still.blank], axis=0)) < MIN_STILL:
        return "too little still ground around it"
    if np.linalg.matrix_rank(plane_terms(still.x, still.y)[still.ratio > CLEAR]) < 3:  # level() can't fit a tilt to these
        return "too few clear matches on the still ground, or all of them in one line"
    if stretch(still, *places) > MAX_STRETCH:
        return "nearly all the still ground is on one side"
    return None


def nearby_scale(still: Table, rule, usual: float, places=(None, None)) -> float | None:
    """The narrowest width that keeps the promise on the still ground, but never under the usual one. None: refuse the hill."""
    if why_not(still, places):
        return None
    right, count = shares(still, rule).T
    fine = np.flatnonzero((WIDTHS >= usual - 1e-9) & (right >= PROMISE) & (count >= MIN_ANSWERED))
    return float(WIDTHS[fine[0]]) if len(fine) else None
