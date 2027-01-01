"""Download one area and year of aerial photos onto a fixed pixel grid."""

import json
import math
import uuid
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from pyproj import Transformer
from rasterio.windows import from_bounds

from streetshift.areas import SIZE_M, Area, bounds
from streetshift.web import search, signed

PX = 0.6  # meters
SIDE = round(SIZE_M / PX)
PHOTOS = Path("data/photos")
GRID_YEAR = 2022
FILLED = 0.99  # a photo with less of its ground than this is not saved
GDAL = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES",
    GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3",
)


class Unusable(LookupError):
    """Photos or a mask that can't be downloaded or read. The message says what is wrong."""


def shape_of(area: Area) -> tuple[int, int]:
    """Rows and columns of its photos."""
    return round(area.size[1] / PX), round(area.size[0] / PX)


def slug(area: Area) -> str:
    return area.name.lower().replace(" ", "-")


def save(path: Path, data: np.ndarray | str) -> None:
    """Written under another name first, so a run that breaks off never leaves half a file behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    half_done = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.part")
    try:
        if isinstance(data, str):
            half_done.write_text(data)
        else:
            with half_done.open("wb") as out:
                np.save(out, data)
        half_done.replace(path)
    finally:
        half_done.unlink(missing_ok=True)


def load(path: Path) -> np.ndarray:
    try:
        return np.load(path)
    except (ValueError, EOFError) as problem:
        raise Unusable(f"{path} is damaged. Delete it and run this again to download it anew.") from problem


def mosaic(sources, origin, shape) -> np.ndarray:
    """Paste gray photos onto one grid without resampling. Earlier sources win; 0 = no data."""
    out = np.zeros(shape, np.uint8)
    for img, tr in sources:
        col, row = (tr.c - origin[0]) / PX, (origin[1] - tr.f) / PX
        if max(abs(col - round(col)), abs(row - round(row))) > 0.01 or abs(tr.a - PX) > 1e-6:
            raise ValueError("photo grids differ")
        col, row = round(col), round(row)
        r0, r1 = max(row, 0), min(row + img.shape[0], shape[0])
        c0, c1 = max(col, 0), min(col + img.shape[1], shape[1])
        if r0 >= r1 or c0 >= c1:
            continue
        part, dest = img[r0 - row : r1 - row, c0 - col : c1 - col], out[r0:r1, c0:c1]
        fill = (dest == 0) & (part > 0)
        dest[fill] = part[fill]
    return out


def flight_map(sources, numbers: list[int], origin, shape) -> np.ndarray:
    """Which flight each pixel of the mosaic came from, 1 and up; 0 = no data."""
    return mosaic([(np.where(img > 0, n, 0).astype(np.uint8), tr) for (img, tr), n in zip(sources, numbers)], origin, shape)


def flights(area: Area, year: int) -> np.ndarray:
    """Saved with the photo by load_area. Photos fetched before this existed have none."""
    return load(PHOTOS / f"{slug(area)}_{year}_flights.npy")


def photo_files(area: Area, year: int) -> list[dict]:
    """Catalog entries for this area and year; the date covering the most ground comes first."""
    epsg, x0, y0, x1, y1 = bounds(area)
    to_deg = Transformer.from_crs(epsg, 4326, always_xy=True)
    files = []
    for f in search("naip", list(to_deg.transform_bounds(x0, y0, x1, y1))):
        p = f["properties"]
        code = int(str(p.get("proj:epsg") or p["proj:code"]).split(":")[-1])
        if p["datetime"][:4] != str(year) or code != epsg:
            continue
        a, _, c, _, _, ff = p["proj:transform"][:6]
        h, w = p["proj:shape"]
        wide = max(0, min(x1, c + w * a) - max(x0, c))
        high = max(0, min(y1, ff) - max(y0, ff - h * a))
        if wide * high > 0:
            files.append(dict(id=f["id"], date=p["datetime"][:10], href=f["assets"]["image"]["href"],
                              x=c, y=ff, px=a, cover=wide * high))
    per_date = {}
    for f in files:
        per_date[f["date"]] = per_date.get(f["date"], 0) + f["cover"]
    return sorted(files, key=lambda f: (-per_date[f["date"]], f["id"]))


def area_grid(area: Area) -> tuple[int, float, float]:
    """(EPSG, west edge, north edge), snapped to the 2022 photo's pixels. Cached."""
    path = PHOTOS / f"{slug(area)}_grid.json"
    if path.exists():
        return tuple(json.loads(path.read_text()))
    epsg, x0, _, _, y1 = bounds(area)
    files = photo_files(area, GRID_YEAR)
    if not files:
        raise Unusable(f"the catalog has no {GRID_YEAR} photos of {area.name}, and every year is lined up with those")
    f = files[0]
    west = f["x"] + math.floor((x0 - f["x"]) / PX) * PX
    north = f["y"] - math.floor((f["y"] - y1) / PX) * PX
    save(path, json.dumps([epsg, round(west, 3), round(north, 3)]))
    return epsg, round(west, 3), round(north, 3)


def read_part(f: dict, x0: float, y1: float, shape=(SIDE, SIDE)) -> tuple[np.ndarray, Affine]:
    """Only the window of this file that overlaps the area, as gray."""
    with rasterio.Env(**GDAL), rasterio.open(signed("naip", f["href"])) as src:
        b, high, wide = src.bounds, shape[0] * PX, shape[1] * PX
        box = max(b.left, x0), max(b.bottom, y1 - high), min(b.right, x0 + wide), min(b.top, y1)
        win = from_bounds(*box, src.transform).round_offsets().round_lengths()
        rgb = src.read([1, 2, 3], window=win).astype(np.float32)
        gray = np.clip(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2], 1, 255).round().astype(np.uint8)
        gray[rgb.sum(0) == 0] = 0
        return gray, src.window_transform(win)


def load_area(area: Area, year: int) -> np.ndarray:
    path = PHOTOS / f"{slug(area)}_{year}.npy"
    if path.exists():
        return load(path)
    _, x0, y1 = area_grid(area)
    files = photo_files(area, year)
    if not files:  # nothing is saved, so the next call asks the catalog again
        raise Unusable(f"the catalog has no {year} photos of {area.name}")
    parts = [read_part(f, x0, y1, shape_of(area)) for f in files]
    img = mosaic(parts, (x0, y1), shape_of(area))
    filled = float((img > 0).mean())
    if filled < FILLED:
        raise Unusable(f"the catalog's {year} photos cover only {filled:.1%} of {area.name}, so nothing was saved")
    days = sorted({f["date"] for f in files})
    save(PHOTOS / f"{slug(area)}_{year}_flights.npy", flight_map(parts, [days.index(f["date"]) + 1 for f in files], (x0, y1), shape_of(area)))
    note = dict(files=[f["id"] for f in files], dates=sorted({f["date"] for f in files}),
                filled=round(filled, 5))
    save(path.with_suffix(".json"), json.dumps(note, indent=1))
    save(path, img)
    return img
