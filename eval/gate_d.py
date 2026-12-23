"""Gate D: the 2019 Ridgecrest earthquake, against a movement map from the US Geological Survey. No pass line.

Check the bars on the photos alone: python -m eval.gate_d check
Save our answers, before the map is here: python -m eval.gate_d answer
Download the map (two files, 900 MB), then compare once, from the tagged commit: python -m eval.gate_d get, then score
"""

import json
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from eval.gate_b2 import CHOICE, load
from streetshift.areas import bounds
from streetshift.dataset import WINDOW
from streetshift.fetch import PX, area_grid, flights, load_area
from streetshift.quake import (AREA, YEARS, Jump, Width, across_pairs, far_enough, jumps, places, read_trace, same_flight,
                               same_side_pairs, to_pixels, width_from_pairs)
from streetshift.slide import measure_at

ANSWERS, RESULT, TAG = "docs/results/gate-d-answers.json", "docs/results/gate-d-score.txt", "gate-d-frozen"
FIELD = Path("data/quake/M7.1_surface_displacement_v5.txt")
MAPS = {way: Path(f"data/quake/usgs_{way}.tif") for way in ("EW", "NS")}
LISTING = "https://www.sciencebase.gov/catalog/item/5ed55a6882ce2832f047f005?format=json"
MAP_NAME = "18JUL07-1020010075CDD400_19JUL14-103001009654C900_west_{}.tif"
SIDE_M, WILD_M, ENOUGH = WINDOW * PX, 10.0, 0.5
GO_ON = 0.40
WAYS = ("east-west", "north-south")


class NotAllowed(RuntimeError):
    pass


@dataclass
class ScoreD:
    places: int
    answered: int
    no_map: int  # answered places where the map has too little data
    right: int
    middle_error: float
    middle_bar: float
    still_right: int  # the guess "nothing moved", on the same places
    still_error: float


def measure() -> tuple[Width, np.ndarray, np.ndarray, Jump]:
    """The width from same-side pairs, then the places along the fault, the direction across it, and the jumps there."""
    a, b = (load_area(AREA, y) for y in YEARS)
    seams = [flights(AREA, y) for y in YEARS]
    _, west, north = area_grid(AREA)
    (rule, usual), box, trace = load(CHOICE), bounds(AREA)[1:], read_trace()
    xy, across = places(trace, box=box)

    def pairs(p, q, width):
        p, q = to_pixels(p, west, north), to_pixels(q, west, north)
        j = jumps(measure_at(a, b, *p.T), measure_at(a, b, *q.T), rule, width)
        j.usable &= same_flight(seams, p, q)[:, None]
        return j

    found = width_from_pairs(pairs(*same_side_pairs(trace, across, box), usual), usual)
    return found, xy, across, pairs(*across_pairs(xy, across), found.width or usual)


def go_on(found: Width, answered: np.ndarray) -> bool:
    return bool(found.width is not None and any(found.ways) and answered.any(1).mean() >= GO_ON)


def middles(img: np.ndarray, at, nodata, xy: np.ndarray, wild: float = WILD_M) -> np.ndarray:
    """The middle value in the 77 m square around each place; NaN if under half of the square has data."""
    out, half = np.full(len(xy), np.nan), SIDE_M / 2
    for i, (x, y) in enumerate(xy):
        c0, r0 = (int(round(v)) for v in ~at @ (x - half, y + half))
        c1, r1 = (int(round(v)) for v in ~at @ (x + half, y - half))
        part = img[max(r0, 0) : max(r1, 0), max(c0, 0) : max(c1, 0)].astype(float)
        good = np.abs(np.where(np.isfinite(part), part, np.inf)) <= wild
        if nodata is not None:
            good &= part != nodata
        if good.sum() >= ENOUGH * (c1 - c0) * (r1 - r0):
            out[i] = np.median(part[good])
    return out


def settle(raw: np.ndarray, across: np.ndarray, field_m: np.ndarray) -> tuple[np.ndarray, float, list[int]]:
    """The map's jumps as meters east and south, west side minus east side. Its description gives neither units nor signs.

    Signs: this rupture is right-lateral and runs north-west, so the west side went north and west.
    Units: centimeters if that brings the middle jump closer to the slips measured in the field.
    """
    assert across[0] > 0 and across[1] > 0, "the rupture should run north-west"
    signs = [int(-np.sign(np.nanmedian(raw[:, k])) or 1) for k in (0, 1)]
    size, field = np.nanmedian(np.hypot(*raw.T)), np.median(field_m)
    scale = 1.0 if abs(np.log(size / field)) <= abs(np.log(size / 100 / field)) else 0.01
    return raw * signs * scale, scale, signs


def score(jump: Jump, ways, truth: np.ndarray) -> list[ScoreD]:
    out = []
    for k in (0, 1):
        said = jump.answered[:, k] & ways[k]
        use = said & np.isfinite(truth[:, k])
        off, bar, true = np.abs(jump.moved_m - truth)[use, k], jump.bars[use, k], np.abs(truth[use, k])
        middle = lambda v: float(np.median(v)) if len(v) else float("nan")
        out.append(ScoreD(len(said), int(said.sum()), int((said & ~use).sum()), int((off <= bar).sum()), middle(off), middle(bar),
                          int((true <= bar).sum()), middle(true)))
    return out


def allow_score(root: Path = Path(".")) -> str:
    """The commit this runs on: tagged, holding the saved answers, with nothing changed since and no result yet."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    if (Path(root) / RESULT).exists():
        raise NotAllowed("this was already scored")
    if not (Path(root) / ANSWERS).exists():
        raise NotAllowed("there are no saved answers")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise NotAllowed("some changes are not committed")
    head = git("rev-parse", "HEAD")
    if not head or git("rev-parse", "--verify", "--quiet", f"{TAG}^{{commit}}") != head:
        raise NotAllowed(f"this commit doesn't have the tag {TAG}")
    return head


def field_slips(box) -> np.ndarray:
    """(N, 3) meters east, meters north, sideways slip in meters: only right-lateral ones inside the box."""
    rows_ = [line.split("\t") for line in FIELD.read_text(encoding="utf8", errors="replace").splitlines()[1:]]
    got = np.array([[float(r[10]), float(r[9]), float(r[5]) / 100] for r in rows_ if len(r) > 11 and r[0] == "1" and r[5] not in ("", "NaN")])
    return got[((got[:, :2] >= box[:2]) & (got[:, :2] <= box[2:])).all(1) & (got[:, 2] > 0)]


def say_width(found: Width, jump: Jump) -> None:
    print(f"same-side pairs, width {found.width or 'none up to 6'}")
    for k, name in enumerate(WAYS):
        print(f"  {name:11s} answered {found.pairs[k]:4d} | inside the bar {found.share[k]:.1%} | may answer: {'yes' if found.ways[k] else 'no'}")
    said = jump.answered & np.array(found.ways)
    print(f"places along the fault {len(said)} | answered in at least one direction {said.any(1).mean():.0%}")
    for k, name in enumerate(WAYS):
        print(f"  {name:11s} answered {said[:, k].sum():3d}" + (f" | middle bar {np.median(jump.bars[said[:, k], k]):.2f} m" if said[:, k].any() else ""))


def read_map(way: str, xy_sets: list[np.ndarray], wild: float) -> list[np.ndarray]:
    import rasterio
    from pyproj import Transformer

    with rasterio.open(MAPS[way]) as src:
        to_map = Transformer.from_crs(26911, src.crs, always_xy=True)  # NAD83 to WGS84: up to 2 m here, small beside 77 m
        img = src.read(1)
        return [middles(img, src.transform, src.nodata, np.stack(to_map.transform(*xy.T), 1), wild) for xy in xy_sets]


def main(what: str) -> None:
    if what in ("check", "answer"):
        found, xy, across, jump = measure()
        say_width(found, jump)
        ok = go_on(found, jump.answered & np.array(found.ways))
        print("\nGo on" if ok else "\nSTOP AND ASK")
        if what == "answer":
            if not ok or any(p.exists() for p in MAPS.values()):
                raise NotAllowed("the check failed, or the map is already here")
            Path(ANSWERS).write_text(json.dumps(dict(width=found.width, ways=found.ways, across=across.tolist(), xy=xy.round(1).tolist(),
                moved=jump.moved_m.round(3).tolist(), bars=[[round(float(v), 3) if np.isfinite(v) else None for v in b] for b in jump.bars],
                usable=jump.usable.tolist())))
        return
    if what == "get":
        allow_score()
        files = {f["name"]: f["url"] for f in json.load(urllib.request.urlopen(LISTING, timeout=60))["files"]}
        for way, path in MAPS.items():
            if not path.exists():
                part = path.with_suffix(".part")
                urllib.request.urlretrieve(files[MAP_NAME.format(way)], part)
                part.rename(path)
            print(path, round(path.stat().st_size / 1e6), "MB")
        return
    if what != "score":
        raise SystemExit(__doc__)
    commit, k = allow_score(), json.loads(Path(ANSWERS).read_text())
    xy, across = np.array(k["xy"]), np.array(k["across"])
    jump = Jump(np.array(k["moved"]), np.array([[np.inf if v is None else v for v in b] for b in k["bars"]]), np.array(k["usable"]))
    sides, field = list(across_pairs(xy, across)), field_slips(bounds(AREA)[1:])
    raw = lambda wild: np.stack([np.subtract(*read_map(way, sides, wild)) for way in MAPS], 1)
    scale = settle(raw(WILD_M * 100), across, field[:, 2])[1]
    again = raw(WILD_M / scale)  # now that the units are known, wild values can be told
    signs = settle(again, across, field[:, 2])[2]
    theirs = again * scale * signs
    lines = [f"commit {commit}", f"width {k['width']}, may answer: {dict(zip(WAYS, k['ways']))}",
             f"map: units x {scale}, signs east {signs[0]:+d}, south {signs[1]:+d} | field slips here {len(field)}, middle {np.median(field[:, 2]):.2f} m"]
    for name, r in zip(WAYS, score(jump, k["ways"], theirs)):
        n = r.answered - r.no_map
        lines += [f"{name}: places {r.places} | answered {r.answered} | no map data {r.no_map} | inside the bar {r.right} of {n}"
                  f" | middle error {r.middle_error:.2f} m | middle bar {r.middle_bar:.2f} m",
                  f"  guess, nothing moved: inside the bar {r.still_right} of {n} | middle error {r.still_error:.2f} m"]
    Path(RESULT).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    Path("runs/gate-d-theirs.json").write_text(json.dumps([[None if np.isnan(v) else round(float(v), 3) for v in t] for t in theirs]))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
