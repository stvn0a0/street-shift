"""Is there enough still ground around the real slide? Counts only: no photos, no survey markers. python -m eval.looks.slide_ground

Still ground is above the sea, over 50 m from any landslide on the state map, and over 150 m from the city's outlines of the moving
area (three files in data/outline, outlines only). The south side is left out, as in the test.
"""

import json
from types import SimpleNamespace
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import shape
from shapely.ops import unary_union

from streetshift.areas import Area, bounds
from streetshift.dataset import grid_points
from streetshift.fetch import PX, SIDE
from streetshift.mask import still_ground
from streetshift.nearby import MAX_STRETCH, MIDDLE_M, MIN_STILL, RING_M, stretch

outlines = [unary_union([shape(f["geometry"]).buffer(0) for f in json.loads(p.read_text())["features"]])
            for p in sorted(Path("data/outline").glob("*.geojson"))]
print("outlines, acres:", ", ".join(f"{o.area / 4046.86:.0f}" for o in outlines))
city = unary_union(outlines)
print(f"together {city.area / 4046.86:.0f} acres, {city.bounds[2] - city.bounds[0]:.0f} m east-west by {city.bounds[3] - city.bounds[1]:.0f} m north-south")
moving = city.buffer(150)
to_lonlat = Transformer.from_crs(26911, 4269, always_xy=True)
west, south, east, north = city.bounds
print("\nEvery 1.5 km square whose middle is inside the outlines, one each 400 m")
short = one_sided = total = 0
for cy in np.arange(south, north, 400):
    for cx in np.arange(west, east, 400):
        if not contains_xy(city, cx, cy):
            continue
        area = Area(f"slide look {cx:.0f} {cy:.0f}", *to_lonlat.transform(cx, cy), "look")
        _, x0, _, _, y1 = bounds(area)
        x, y = grid_points((SIDE, SIDE))
        e, s = (x - SIDE / 2) * PX, (y - SIDE / 2) * PX
        ring = (np.maximum(np.abs(e), np.abs(s)) > RING_M) & (s <= RING_M)
        state = still_ground(area)[y, x]
        still = state & ~contains_xy(moving, x0 + x * PX, y1 - y * PX)
        inside = (np.maximum(np.abs(e), np.abs(s)) <= MIDDLE_M) & contains_xy(city, x0 + x * PX, y1 - y * PX)
        n = (ring & still).sum()
        keep = ring & still
        far = stretch(SimpleNamespace(x=x[keep], y=y[keep], blank=np.zeros(n, bool))) if n > 3 else np.inf
        lopsided = n >= MIN_STILL and far > MAX_STRETCH
        total, short, one_sided = total + 1, short + (n < MIN_STILL), one_sided + lopsided
        print(f"  {area.lat:.4f} {area.lon:.4f} | still by the state map {(ring & state).sum():4d} | by both {n:4d}{'  TOO FEW' if n < MIN_STILL else ''} | stretch {far:.1f}{'  ONE SIDE' if lopsided else ''}"
              f" | {inside.sum() / (np.maximum(np.abs(e), np.abs(s)) <= MIDDLE_M).sum():.0%} of the square is moving ground", flush=True)
print(f"\nOf {total} squares: {short} have under {MIN_STILL} still patches, {one_sided} more have them nearly all on one side, {total - short - one_sided} can be judged")
