"""Where the real slide is on its wide photo: what is moving, what is still, and where the sea starts. Outlines only, no survey."""

import json
from pathlib import Path
from typing import Callable

import numpy as np
import torch
from scipy.ndimage import distance_transform_edt, map_coordinates
from shapely import contains_xy
from shapely.geometry import shape as to_shape
from shapely.ops import unary_union

from streetshift.fetch import PX
from streetshift.mask import BUFFER_M, CELL_M, SEA_M

WEST, NORTH = 371000, 3738200  # corner of the saved photos, UTM zone 11 north
SHAPE = (8000, 9333)
CLEAR_M = 150  # distance kept from the city's outlines
REACH_M = 1500  # still ground further than this says little about the slide
SLIDE = Path("data/slide")
COARSE = 8  # pixels per cell of the soft edge
EDGE_PX = 50


class Layout:
    def __init__(self, outline, old_slides, height: np.ndarray):
        self.outline, self.height = outline, height
        self.near = outline.buffer(CLEAR_M)
        self.around = outline.buffer(CLEAR_M + REACH_M)
        self.old = old_slides.buffer(BUFFER_M)

    def land(self, x, y) -> np.ndarray:
        rows = (np.asarray(y) * PX / CELL_M).astype(int).clip(0, self.height.shape[0] - 1)
        cols = (np.asarray(x) * PX / CELL_M).astype(int).clip(0, self.height.shape[1] - 1)
        return self.height[rows, cols] > SEA_M

    def sort(self, x, y) -> tuple[np.ndarray, np.ndarray]:
        """Which points are inside the outline, and which are still ground around it."""
        east, north = WEST + np.asarray(x) * PX, NORTH - np.asarray(y) * PX
        land = self.land(x, y)
        still = contains_xy(self.around, east, north) & ~contains_xy(self.near, east, north) & ~contains_xy(self.old, east, north)
        return contains_xy(self.outline, east, north) & land, still & land


def read_shapes(path: Path):
    return unary_union([to_shape(f["geometry"]).buffer(0) for f in json.loads(path.read_text())["features"] if f["geometry"]])


def real_layout() -> Layout:
    outline = unary_union([read_shapes(p) for p in sorted(Path("data/outline").glob("*.geojson"))])
    return Layout(outline, read_shapes(SLIDE / "cgs10.geojson"), np.load(SLIDE / "dem.npy"))


def photo(year: int) -> np.ndarray:
    return np.load(SLIDE / f"g{year}.npy")


def soft_edge(outline, shape) -> Callable:
    """1 inside the outline and 0 outside, going from one to the other over about 30 m, as a function of the pixel."""
    y, x = np.mgrid[0 : shape[0] // COARSE + 2, 0 : shape[1] // COARSE + 2] * COARSE
    inside = contains_xy(outline, WEST + x.ravel() * PX, NORTH - y.ravel() * PX).reshape(x.shape)
    deep = (distance_transform_edt(inside) - distance_transform_edt(~inside)) * COARSE
    w = np.clip(deep / EDGE_PX + 0.5, 0, 1)
    w = (w * w * (3 - 2 * w)).astype(np.float32)

    def weight(x, y):
        if not torch.is_tensor(x):
            return map_coordinates(w, [np.asarray(y, float) / COARSE, np.asarray(x, float) / COARSE], order=1, mode="nearest")
        r, c = (y / COARSE).clamp(0, w.shape[0] - 1), (x / COARSE).clamp(0, w.shape[1] - 1)
        r0, c0 = r.long().clamp(max=w.shape[0] - 2), c.long().clamp(max=w.shape[1] - 2)
        t, u, v = torch.as_tensor(w, device=x.device), r - r0, c - c0
        return (t[r0, c0] * (1 - u) + t[r0 + 1, c0] * u) * (1 - v) + (t[r0, c0 + 1] * (1 - u) + t[r0 + 1, c0 + 1] * u) * v

    return weight
