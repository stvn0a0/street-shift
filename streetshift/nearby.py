"""Error bars that check themselves on still ground around the hillside, in the same two photos.

Ground near a landslide that hasn't moved shows how wrong the tool is here: any move it measures there is its own mistake.
"""

import dataclasses

import numpy as np

from streetshift.bars import PROMISE, answer
from streetshift.dataset import Table, fit_plane, plane_at, versions
from streetshift.fetch import PX, SIDE
from streetshift.rivals import signals

MIDDLE_M, RING_M = 750, 850  # half the square being judged, and where the still ground around it starts
MIN_STILL = 500  # fewer still patches than this can't judge a hill
MIN_ANSWERED = 100  # nor can a share worked out from fewer answers than this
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
    """Take out the overall tilt between the photos as seen from the still ground alone."""
    use = ring & (t.ratio > 1.5)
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


def nearby_scale(still: Table, rule, usual: float) -> float | None:
    """The narrowest width that keeps the promise on the still ground, but never under the usual one. None: refuse the hill."""
    places = np.unique(np.stack([still.x, still.y], 1)[~still.blank], axis=0)
    if len(places) < MIN_STILL:
        return None
    right, count = shares(still, rule).T
    fine = np.flatnonzero((right >= PROMISE) & (count >= MIN_ANSWERED))
    return max(float(WIDTHS[fine[0]]), usual) if len(fine) else None
