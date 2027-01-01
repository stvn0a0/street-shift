"""Download areas: python -m streetshift.get "Topanga" "Hollywood Hills", or --new for the 12 new hills (2022 and 2024 only)"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from streetshift.areas import AREAS
from streetshift.fetch import FILLED, PHOTOS, Unusable, area_grid, load_area, slug
from streetshift.mask import MASKS, still_ground

YEARS = (2020, 2022, 2024)
CONNECTIONS = 6


def main(names: list[str], years=YEARS) -> None:
    known, wanted = {a.name.lower() for a in AREAS}, {n.lower() for n in names}
    unknown = [n for n in names if n.lower() not in known]
    if unknown or not names:
        raise SystemExit((f"unknown area: {', '.join(unknown)}" if unknown else "name at least one area, in quotes")
                         + f"\nThe areas are: {', '.join(a.name for a in AREAS)}")
    areas, problems = [], []
    for a in (a for a in AREAS if a.name.lower() in wanted):
        try:
            area_grid(a)
            still_ground(a)
        except Unusable as problem:
            problems.append(str(problem))
            continue
        areas.append(a)
        note = json.loads((MASKS / f"{slug(a)}.json").read_text())
        if not note["still"]:  # an older version saved this when the elevations were missing
            problems.append(f"no still ground was found in {a.name}: if that is wrong, delete {MASKS / f'{slug(a)}.npy'} and run this again")
        print(a.name, note, flush=True)

    def one(job):
        area, year = job
        try:
            load_area(area, year)
        except Unusable as problem:
            problems.append(str(problem))
            return
        note = json.loads((PHOTOS / f"{slug(area)}_{year}.json").read_text())
        flag = "" if note["filled"] >= FILLED else "  <-- TOO EMPTY"
        if flag:  # saved by an older version
            problems.append(f"the saved {year} photo of {area.name} is too empty: delete {PHOTOS / f'{slug(area)}_{year}.npy'} and run this again")
        print(area.name, year, note["dates"], len(note["files"]), "files, filled", note["filled"], flag, flush=True)

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        list(pool.map(one, [(a, y) for a in areas for y in years]))
    if problems:
        raise SystemExit("Not everything was downloaded:\n" + "\n".join(problems))


if __name__ == "__main__":
    if sys.argv[1:] == ["--new"]:
        main([a.name for a in AREAS if a.split == "new"], (2022, 2024))
    else:
        main(sys.argv[1:])
