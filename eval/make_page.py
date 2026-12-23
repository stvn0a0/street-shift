"""Builds the page into site/, and one file to open without a server: python -m eval.make_page
Look at the candidate patches first: python -m eval.make_page look"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from eval.gate_c import EAST, SOUTH, measure
from eval.slide_check import wide
from streetshift.areas import AREAS
from streetshift.early import SEED
from streetshift.fetch import PX, load_area
from streetshift.layout import SHAPE, soft_edge
from streetshift.mask import still_ground
from streetshift.nearby import rows
from streetshift.page import CUT, fine_grid, patch_entry, why
from streetshift.pairs import add_inside
from streetshift.slide import answer_each, measure_at, measure_grid
from streetshift.survey import markers

NUMBERS = 6  # survey numbers shown
DROPPED = {0, 1, 2, 3, 4, 10, 13, 28, 31, 35}  # candidates left out after looking at them; the reasons are in docs/page-patches.md


def candidates(s) -> list[tuple[dict, bytes]]:
    """Survey points that were used while building, places the tool refused, and hills where the ground was moved on purpose."""
    rng, out = np.random.default_rng(SEED), []
    m = markers("opened")
    t = measure_at(s.a, s.b, m.x, m.y, s.layout.land(m.x, m.y))
    each = answer_each(t, s.ground, s.rule, s.usual)
    for i in rng.permutation(np.flatnonzero(each.answered[:, SOUTH])):
        out.append(patch_entry(s.a, s.b, t, each, i, "survey", truth=m.moved_m[i]))
    t = fine_grid(s.a, s.b, s.layout)
    each = answer_each(t, s.ground, s.rule, s.usual)
    state = np.array(why(t, each, s.ground))
    groups = [rng.choice(np.flatnonzero(state == k), 5, replace=False) for k in ("alike", "neighbors", "unsure")]
    for i in np.stack(groups, 1).ravel():
        out.append(patch_entry(s.a, s.b, t, each, i, "refused", state=str(state[i])))
    weight = soft_edge(s.layout.outline, SHAPE)
    hills = [wide(h) for h in AREAS if h.split == "reserve"]
    for number, hill in enumerate(hills):
        pair = add_inside(load_area(hill, 2022), load_area(hill, 2024), int(np.random.SeedSequence([SEED, 6, number]).generate_state(1)[0]), weight)
        t, ok = measure_grid(pair.a, pair.b), still_ground(hill)
        inside, still = s.layout.sort(t.x, t.y)
        true, usable = pair.true_shift(t.x, t.y) * PX, ok[t.y, t.x]
        target = inside & usable & np.isfinite(true).all(1)
        true, ground, t = true[target], rows(t, still & usable), rows(t, target)
        each = answer_each(t, ground, s.rule, s.usual)
        seen, off = each.answered[:, SOUTH], np.abs(each.moved_m - true)[:, SOUTH] > each.bars[:, SOUTH]
        for which, n in ((seen & ~off & (np.abs(true[:, SOUTH]) > 1), 3), (seen & off, 4)):
            for i in rng.permutation(np.flatnonzero(which))[:n]:
                out.append(patch_entry(pair.a, pair.b, t, each, i, "known shift", truth=true[i]))
    return out


def sheet(found: list[tuple[dict, bytes]], path: Path, zoom: int = 2) -> None:
    side, across = CUT * zoom, 3
    page = Image.new("L", (across * (2 * side + 12), -(-len(found) // across) * (side + 18)))
    for n, (e, pixels) in enumerate(found):
        left, top = n % across * (2 * side + 12), n // across * (side + 18)
        for k, img in enumerate(np.frombuffer(pixels, np.uint8).reshape(2, CUT, CUT)):
            page.paste(Image.fromarray(img).resize((side, side)), (left + k * (side + 2), top + 16))
        ImageDraw.Draw(page).text((left, top + 2), f"{n} {e['kind']} {e.get('state', '')} south {e['south']} bar {e['bar']} truth {e.get('truth')} inside {e.get('inside')}", fill=255)
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)


if __name__ == "__main__":
    if sys.argv[1:] == ["look"]:
        found = candidates(measure())
        for k in range(0, len(found), 12):
            sheet(found[k : k + 12], Path(f"runs/page/look{k // 12}.png"))
        for n, (e, _) in enumerate(found):
            print(n, e)
