"""The city's survey markers: how far each one moved between the two photos.

Half of them, in the 400 m cells whose index sum is odd, are sealed until the final score. They are dropped here, before
anything else sees the table. No message from this file may hold a reading, a place or a count of them.
"""

import datetime as dt
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pyproj import Transformer

from streetshift.fetch import PX
from streetshift.layout import NORTH, SHAPE, WEST

SURVEY = Path("data/survey/pos.json")
DATES = ["September 28, 2021", "October 10, 2022", "October 10, 2023", "January 13, 2024", "March 8, 2024",
         "April 17, 2024", "May 28, 2024"]
PHOTO_DAYS = (dt.datetime(2022, 5, 11), 396), (dt.datetime(2024, 5, 6), 60)  # and the longest gap between surveys around it, days
FOOT = 1200 / 3937  # the survey foot, in meters
FAR = 4.0  # meters a marker may move between two surveys and still be linked
CELL_M = 400
EDGE = 70  # pixels from the photo's edge
TAG = "gate-c-frozen"
SEAL = "runs/gate-c-opened-the-seal.json"  # written just before the sealed markers are read
RESULT = "runs/gate-c-sealed.json"  # written as soon as they are answered


class NotAllowed(RuntimeError):
    pass


@dataclass
class Markers:
    x: np.ndarray  # place in the 2022 photo, pixels
    y: np.ndarray
    moved_m: np.ndarray  # (N, 2) meters east and south between the two photo days
    cell: np.ndarray  # which 400 m cell, as a number that says nothing about where it is


def allow_sealed(root: Path = Path(".")) -> str:
    """The commit this runs on, if the sealed markers may be opened: tagged, nothing uncommitted, and no result yet.

    A run that broke off after the seal was opened, before any result was saved, may be finished on the same commit.
    """
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    if (Path(root) / RESULT).exists():
        raise NotAllowed("the sealed markers were already opened and answered")
    head = git("rev-parse", "HEAD")
    if not head or git("rev-parse", "--verify", "--quiet", f"{TAG}^{{commit}}") != head:
        raise NotAllowed(f"sealed markers open only on the commit with the tag {TAG}")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise NotAllowed("some changes are not committed")
    seal = Path(root) / SEAL
    if seal.exists() and json.loads(seal.read_text())["commit"] != head:
        raise NotAllowed("the sealed markers were opened on some other commit")
    return head


def link(surveys: list[np.ndarray]) -> list[dict[int, np.ndarray]]:
    """Follow each marker from survey to survey by place: the nearest one, if it is close and nothing else is nearly as close."""
    tracks = [{0: p} for p in surveys[0]]
    for k in range(1, len(surveys)):
        new, last = surveys[k], np.array([t[max(t)] for t in tracks])
        far = np.hypot(*(new[:, None] - last[None]).transpose(2, 0, 1)) * FOOT
        used = set()
        for i in range(len(new)):
            j, second = far[i].argmin(), np.sort(far[i])[1] if len(last) > 1 else np.inf
            if far[i, j] < FAR * (k - max(tracks[j])) and far[:, j].argmin() == i and second > 2 * far[i, j] + 1:
                tracks[j][k] = new[i]
                used.add(i)
        tracks += [{k: new[i]} for i in range(len(new)) if i not in used and far[i].min() > 2 * FAR]
    return tracks


def place_on(track: dict[int, np.ndarray], day: dt.datetime, longest: int) -> np.ndarray | None:
    days = [dt.datetime.strptime(d, "%B %d, %Y") for d in DATES]
    before, after = [k for k in track if days[k] <= day], [k for k in track if days[k] > day]
    if not before or not after:
        return None
    first, then = max(before), min(after)
    gap = (days[then] - days[first]).days
    if gap > longest:
        return None
    part = (day - days[first]).days / gap
    return track[first] * (1 - part) + track[then] * part


def markers(which: str, path: Path | None = None, root: Path = Path(".")) -> Markers:
    if which not in ("opened", "sealed"):
        raise ValueError("ask for opened or sealed")
    if which == "sealed":
        seal = Path(root) / SEAL
        commit = allow_sealed(root)
        seal.parent.mkdir(parents=True, exist_ok=True)
        seal.write_text(json.dumps(dict(commit=commit)))
    try:
        held = json.loads(Path(path or SURVEY).read_text())
        surveys = [np.unique(np.array(held[d], dtype=float), axis=0) for d in DATES]
    except Exception:
        raise ValueError("the survey file can't be read") from None
    to_utm, found = Transformer.from_crs(2229, 26911, always_xy=True), []
    for track in link(surveys):
        ends = [place_on(track, day, longest) for day, longest in PHOTO_DAYS]
        if any(p is None for p in ends):
            continue
        (e0, n0), (e1, n1) = (to_utm.transform(p[1], p[0]) for p in ends)
        found.append((e0, n0, e1 - e0, n0 - n1))
    m = np.array(found).reshape(-1, 4)
    row, col = (m[:, 0] // CELL_M).astype(int), (m[:, 1] // CELL_M).astype(int)
    m, row, col = (v[(row + col) % 2 == (which == "sealed")] for v in (m, row, col))
    x, y = (m[:, 0] - WEST) / PX, (NORTH - m[:, 1]) / PX
    keep = (x > EDGE) & (x < SHAPE[1] - EDGE) & (y > EDGE) & (y < SHAPE[0] - EDGE)
    ids, cell = np.unique(row[keep] * 100_000 + col[keep], return_inverse=True)
    cell = np.random.default_rng().permutation(len(ids))[cell]
    return Markers(x[keep], y[keep], m[keep, 2:], cell)
