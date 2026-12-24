"""Builds the page into site/, and one file to open without a server: python -m eval.make_page
Look at the candidate patches first: python -m eval.make_page look
Only the words, look and scripts changed: python -m eval.make_page dress"""

import base64
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from core import build as core
from eval.draw_gate_d import for_page
from eval.gate_c import MOVED_M, SOUTH, measure
from eval.slide_check import wide
from streetshift.areas import AREAS
from streetshift.early import SEED
from streetshift.fetch import PX, load_area
from streetshift.layout import SHAPE, soft_edge
from streetshift.mask import still_ground
from streetshift.match import STEP
from streetshift.nearby import rows
from streetshift.page import CUT, fine_grid, map_cells, patch_entry, pick, reads_right, shares_of_bar, why
from streetshift.pairs import add_inside
from streetshift.slide import answer_each, measure_at, measure_grid
from streetshift.survey import markers

SITE, PREVIEW, WEB = Path("site"), Path("build/preview.html"), Path("web/page")
AROUND = 300  # pixels of photo kept around the slide on the map
NUMBERS = 6  # survey numbers shown
DROPPED = {0, 1, 2, 3, 4, 10, 13, 28, 31, 35, 40, 41, 42, 43}  # candidates left out after looking at them; the reasons are in docs/page-patches.md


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


def map_photos(s, cells: dict) -> tuple[dict, list[Image.Image]]:
    """Both photos around the slide at half size, 1.2 m a pixel, with the answers placed on them."""
    left, top = (max(min(cells[k]) - AROUND, 0) // 2 * 2 for k in "xy")
    right, low = min(max(cells["x"]) + AROUND, SHAPE[1]) // 2 * 2, min(max(cells["y"]) + AROUND, SHAPE[0]) // 2 * 2
    size = (right - left) // 2, (low - top) // 2
    photos = [Image.fromarray(p[top:low, left:right]).resize(size, Image.Resampling.LANCZOS) for p in (s.a, s.b)]
    placed = dict(cells, x=[(v - left) // 2 for v in cells["x"]], y=[(v - top) // 2 for v in cells["y"]])
    return dict(width=size[0], height=size[1], step=STEP // 4, **placed), photos


def errors(s) -> list[float]:
    """How far off the tool was at each marker used while building that had moved over 1 m."""
    m = markers("opened")
    each = answer_each(measure_at(s.a, s.b, m.x, m.y, s.layout.land(m.x, m.y)), s.ground, s.rule, s.usual)
    use = each.answered[:, SOUTH] & (np.hypot(*m.moved_m.T) > MOVED_M)
    return shares_of_bar((each.moved_m - m.moved_m)[use, SOUTH], each.bars[use, SOUTH])


def build() -> None:
    s = measure()
    found = candidates(s)
    chosen = pick([e["kind"] for e, _ in found], [e.get("inside") is False for e, _ in found],
                  DROPPED | {i for i, (e, _) in enumerate(found) if not reads_right(e)})
    entries, surveys = [], 0
    for e, _ in (found[i] for i in chosen):
        surveys += e["kind"] == "survey"
        entries.append({k: v for k, v in e.items() if k != "truth" or e["kind"] != "survey" or surveys <= NUMBERS})
    placed, photos = map_photos(s, map_cells(s.a, s.b, s.layout, s.ground, s.rule, s.usual))
    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir()
    for name, data in (("patches", entries), ("map", placed), ("errors", errors(s))):
        (SITE / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    (SITE / "patches.bin").write_bytes(b"".join(found[i][1] for i in chosen))
    for year, photo in zip((2022, 2024), photos):
        photo.save(SITE / f"{year}.webp", quality=60)
    dress()


def dress() -> None:
    """The words, the look and the scripts, around data that is already there; and everything again in one file."""
    shutil.copy(core.build()[1], SITE / "matcher.wasm")
    words = (WEB / "index.html").read_text(encoding="utf8")
    words = words.replace("<!-- fault chart -->", for_page())
    (SITE / "index.html").write_text(re.sub(r' data-from="[^"]+"', "", words), encoding="utf8", newline="\n")
    shutil.copy(WEB / "style.css", SITE)
    shutil.copy(WEB / "_headers", SITE)
    subprocess.run(["node", "--disable-warning=ExperimentalWarning", str(WEB / "build.mjs"), str(SITE / "page.js")], check=True)
    read = lambda name: (SITE / name).read_text(encoding="utf8")
    packed = {p.name: base64.b64encode(p.read_bytes()).decode() for p in sorted(SITE.iterdir()) if p.suffix in (".json", ".bin", ".webp", ".wasm")}
    whole = read("index.html").replace('<link rel="stylesheet" href="style.css">', f"<style>{read('style.css')}</style>")
    whole = whole.replace('<script type="module" src="page.js"></script>',
                          f"<script>globalThis.PACKED={json.dumps(packed)}</script><script type=\"module\">{read('page.js')}</script>")
    PREVIEW.write_text(whole, encoding="utf8")
    for p in sorted(SITE.iterdir()):
        print(f"{p.name:14s} {p.stat().st_size / 1000:7.0f} KB")
    print(f"{'all together':14s} {sum(p.stat().st_size for p in SITE.iterdir()) / 1000:7.0f} KB")


if __name__ == "__main__":
    if sys.argv[1:] == ["dress"]:
        dress()
    elif sys.argv[1:] == ["look"]:
        found = candidates(measure())
        for k in range(0, len(found), 12):
            sheet(found[k : k + 12], Path(f"runs/page/look{k // 12}.png"))
        for n, (e, _) in enumerate(found):
            print(n, e)
    else:
        build()
