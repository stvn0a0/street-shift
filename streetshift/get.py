"""Download areas: python -m streetshift.get "Topanga" "Hollywood Hills", or --new for the 12 new hills (2022 and 2024 only)"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from streetshift.areas import AREAS
from streetshift.fetch import PHOTOS, area_grid, load_area, slug
from streetshift.mask import MASKS, still_ground

YEARS = (2020, 2022, 2024)
CONNECTIONS = 6


def main(names: list[str], years=YEARS) -> None:
    areas = [a for a in AREAS if a.name in names]
    if len(areas) != len(names):
        raise SystemExit(f"unknown area in {names}")
    for a in areas:
        area_grid(a)
        still_ground(a)
        print(a.name, json.loads((MASKS / f"{slug(a)}.json").read_text()), flush=True)

    def one(job):
        area, year = job
        load_area(area, year)
        note = json.loads((PHOTOS / f"{slug(area)}_{year}.json").read_text())
        flag = "" if note["filled"] > 0.99 else "  <-- TOO EMPTY"
        print(area.name, year, note["dates"], len(note["files"]), "files, filled", note["filled"], flag, flush=True)

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        list(pool.map(one, [(a, y) for a in areas for y in years]))


if __name__ == "__main__":
    if sys.argv[1:] == ["--new"]:
        main([a.name for a in AREAS if a.split == "new"], (2022, 2024))
    else:
        main(sys.argv[1:])
