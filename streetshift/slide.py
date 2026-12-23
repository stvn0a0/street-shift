"""How far ground moved on a wide pair of photos, compared with still ground around it. Each direction answers by itself."""

from dataclasses import dataclass

import numpy as np

from streetshift.bars import MAX_BAR_M
from streetshift.dataset import MARGIN, REACH, Table, around_field, grid_axis, grid_points, join, neighbor_gap, wide_signs
from streetshift.fetch import PX
from streetshift.match import STEP, match
from streetshift.nearby import level, nearby_scale, rows, why_not
from streetshift.pairs import LIMIT


@dataclass
class Each:
    moved_m: np.ndarray  # (N, 2) meters east and south, compared with the still ground
    bars: np.ndarray  # (N, 2) half-widths in meters
    answered: np.ndarray  # (N, 2) False means "cannot tell" in that direction
    width: float | None  # None: everything was refused
    reason: str = ""


def _table(x, y, shift, ratio, back_px, gap, signs) -> Table:
    """The truth isn't known here, so error_m holds the whole measured move until the still ground's tilt is taken out."""
    n = len(x)
    return Table(x=x, y=y, area=np.full(n, "slide"), block=np.full(n, ""), shift=shift, true=np.zeros((n, 2)), error_m=shift * PX,
                 ratio=ratio, back_px=back_px, neighbor_px=gap, patch_a=None, patch_b=None, score_map=None, wide=None, wide_signs=signs)


def _both_ways(a, b, x, y):
    m = match(a, b, x, y)
    to = np.rint(m.shift).astype(int)
    back = match(b, a, x + to[:, 0], y + to[:, 1]).shift
    return m.shift, m.ratio, np.hypot(*(m.shift + back).T)


def measure_grid(a: np.ndarray, b: np.ndarray) -> Table:
    x, y = grid_points(a.shape)
    rows_, cols = len(grid_axis(a.shape[0])), len(grid_axis(a.shape[1]))
    shift, ratio, back_px = _both_ways(a, b, x, y)
    gap = neighbor_gap(np.where(ratio[:, None] > 0, shift, np.nan), rows_, cols)
    return _table(x, y, shift, ratio, back_px, gap, wide_signs(around_field(shift, ratio, rows_, cols, np.arange(len(x)))))


def measure_at(a: np.ndarray, b: np.ndarray, x, y, land=None) -> Table:
    """One patch centered on each point, with its warning signs from the 13 x 13 patches around it.

    A point too near the photo's edge, or not on land, comes back blank: "cannot tell".
    """
    x, y = np.rint(np.asarray(x, float)).astype(int), np.rint(np.asarray(y, float)).astype(int)
    if not len(x):
        return _table(x, y, np.zeros((0, 2)), np.zeros(0), np.zeros(0), np.zeros(0), np.zeros((0, 6)))
    side, steps = 2 * REACH + 1, np.arange(-REACH, REACH + 1) * STEP
    gx = (x[:, None, None] + np.broadcast_to(steps[None], (side, side))).reshape(len(x), -1)
    gy = (y[:, None, None] + np.broadcast_to(steps[:, None], (side, side))).reshape(len(x), -1)
    fits = (gx >= MARGIN) & (gx <= a.shape[1] - MARGIN) & (gy >= MARGIN) & (gy <= a.shape[0] - MARGIN)
    shift, ratio, back_px = np.zeros((*gx.shape, 2)), np.zeros(gx.shape), np.zeros(gx.shape)
    shift[fits], ratio[fits], back_px[fits] = _both_ways(a, b, gx[fits], gy[fits])
    own = side * side // 2
    gap, signs = np.zeros(len(x)), np.zeros((len(x), 6))
    for i in range(len(x)):
        gap[i] = neighbor_gap(np.where(ratio[i, :, None] > 0, shift[i], np.nan), side, side)[own]
        signs[i] = wide_signs(around_field(shift[i], ratio[i], side, side, np.array([own])))[0]
    here = ratio[:, own].copy()
    if land is not None:
        here[~np.asarray(land)] = 0
    return _table(x, y, shift[:, own], here, back_px[:, own], gap, signs)


def answer_each(target: Table, still: Table, rule, usual: float) -> Each:
    both = join([target, still])
    ring = np.arange(len(both)) >= len(target)
    flat = level(both, ring)
    places = target.x[~target.blank], target.y[~target.blank]
    nothing = np.zeros((len(target), 2), bool)
    ground, here = rows(flat, ring), rows(flat, ~ring)
    if not len(places[0]):
        return Each(here.error_m, np.full((len(target), 2), np.inf), nothing, None, "nothing to see at these places")
    width = nearby_scale(ground, rule, usual, places)
    if width is None:
        return Each(here.error_m, np.full((len(target), 2), np.inf), nothing, None,
                    why_not(ground, places) or "even the still ground is measured too badly here")
    bars = rule.bars(here) * width
    fine = (np.abs(here.shift) <= LIMIT).all(1) & ~here.blank
    return Each(here.error_m, bars, (bars <= MAX_BAR_M) & fine[:, None], width)
