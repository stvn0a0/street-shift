"""Which ground can be trusted to have stayed still."""

import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import from_bounds
from shapely.geometry import shape as to_shape
from urllib.parse import urlencode

from streetshift.areas import Area
from streetshift.fetch import GDAL, PX, SIDE, Unusable, area_grid, load, save, shape_of, slug
from streetshift.web import get_json, search, signed

BUFFER_M = 50
SEA_M = 8.0
CELL_M = 10
MASKS = Path("data/masks")
LANDSLIDES = ("https://gis.conservation.ca.gov/server/rest/services/CGS/"
              "LandslideInventory_DC1_Younger/MapServer/10/query")


def usable(slides, height: np.ndarray, origin, shape) -> np.ndarray:
    """True where ground is above the sea and over 50 m from any mapped landslide."""
    grid = from_origin(origin[0], origin[1], PX, PX)
    ok = np.ones(shape, bool)
    if slides:
        ok = geometry_mask([s.buffer(BUFFER_M) for s in slides], shape, grid)
    rows = (np.arange(shape[0]) * PX / CELL_M).astype(int).clip(max=height.shape[0] - 1)
    cols = (np.arange(shape[1]) * PX / CELL_M).astype(int).clip(max=height.shape[1] - 1)
    return ok & (np.nan_to_num(height, nan=-1.0)[rows[:, None], cols[None]] > SEA_M)


def landslides(epsg: int, x0: float, y0: float, x1: float, y1: float) -> list:
    found, start = [], 0
    while True:
        query = dict(where="1=1", geometry=f"{x0},{y0},{x1},{y1}", geometryType="esriGeometryEnvelope",
                     inSR=epsg, outSR=epsg, outFields="OBJECTID", f="geojson", resultOffset=start)
        page = get_json(f"{LANDSLIDES}?{urlencode(query)}")
        if "features" not in page:
            raise RuntimeError(f"landslide map gave no answer: {page}")
        found += [to_shape(f["geometry"]).buffer(0) for f in page["features"] if f["geometry"]]
        more = page.get("exceededTransferLimit") or page.get("properties", {}).get("exceededTransferLimit")
        if not more or not page["features"]:
            return found
        start += len(page["features"])


def heights(epsg: int, x0: float, y1: float, shape=(SIDE, SIDE)) -> np.ndarray:
    high, wide = shape[0] * PX, shape[1] * PX
    box = transform_bounds(epsg, 4269, x0, y1 - high, x0 + wide, y1)
    out = np.full((round(high / CELL_M), round(wide / CELL_M)), np.nan, np.float32)
    for f in search("3dep-seamless", list(box)):
        if f["properties"].get("gsd") != 10:
            continue
        with rasterio.Env(**GDAL), rasterio.open(signed("3dep-seamless", f["assets"]["data"]["href"])) as src:
            b = src.bounds
            part = max(b.left, box[0] - 0.001), max(b.bottom, box[1] - 0.001), min(b.right, box[2] + 0.001), min(b.top, box[3] + 0.001)
            if part[0] >= part[2] or part[1] >= part[3]:
                continue
            win = from_bounds(*part, src.transform).round_offsets().round_lengths()
            one = np.full_like(out, np.nan)
            reproject(src.read(1, window=win), one, src_transform=src.window_transform(win), src_crs=src.crs,
                      src_nodata=src.nodata, dst_transform=from_origin(x0, y1, CELL_M, CELL_M), dst_crs=epsg,
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
            out = np.where(np.isnan(out), one, out)
    return out


def still_ground(area: Area) -> np.ndarray:
    path = MASKS / f"{slug(area)}.npy"
    if path.exists():
        return load(path)
    epsg, x0, y1 = area_grid(area)
    shape = shape_of(area)
    high, wide = shape[0] * PX, shape[1] * PX
    slides = landslides(epsg, x0 - BUFFER_M, y1 - high - BUFFER_M, x0 + wide + BUFFER_M, y1 + BUFFER_M)
    height = heights(epsg, x0, y1, shape)
    if not np.isfinite(height).any():  # nothing is saved, so the next call asks the catalog again
        raise Unusable(f"the catalog has no elevations for {area.name}")
    ok = usable(slides, height, (x0, y1), shape)
    save(path.with_suffix(".json"), json.dumps(dict(landslides=len(slides), still=round(float(ok.mean()), 4))))
    save(path, ok)
    return ok
