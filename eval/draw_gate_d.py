"""Draw our jumps beside the USGS map's along the fault, from the saved results: python -m eval.draw_gate_d"""

import json
from pathlib import Path

import numpy as np

from eval.gate_d import ANSWERS, THEIRS, field_slips
from streetshift.areas import bounds
from streetshift.bars import MAX_BAR_M
from streetshift.quake import AREA

OUT = Path("docs/gate-d.svg")
OURS, USGS, FIELD, BACK, INK, SOFT, GRID = "#338ced", "#e76624", "#00a888", "#191919", "#efefef", "#9c9c9c", "#333333"
LEFT, WIDE, HIGH, GAP, TOP = 62, 800, 200, 62, 100


def saved():
    """Kilometers along the fault, our jumps, bars and which are answers, the map's jumps, the fault's direction, and its south-east end."""
    k = json.loads(Path(ANSWERS).read_text())
    xy, across, moved = np.array(k["xy"]), np.array(k["across"]), np.array(k["moved"])
    bars = np.array([[np.inf if v is None else v for v in b] for b in k["bars"]])
    said = np.array(k["usable"]) & (bars <= MAX_BAR_M) & k["ways"]
    theirs = np.array(json.loads(Path(THEIRS).read_text()), float)
    along = np.array([-across[1], across[0]])  # toward the north-west
    start = (xy @ along).min()
    return (xy @ along - start) / 1000, moved, bars, said, theirs, along, start


def for_page() -> str:
    """A smaller chart that can still be read on a phone. The page's style sheet gives the colors."""
    km, moved, bars, said, theirs, _, _ = saved()
    left, wide, high, out = 40, 372, 150, []
    x = lambda v: left + v / 11 * wide
    text = lambda at_x, at_y, words, more="": out.append(f'<text x="{at_x:.1f}" y="{at_y:.1f}"{more}>{words}</text>')
    out.append('<circle class="ours" cx="46" cy="10" r="4"/><circle class="usgs" cx="236" cy="10" r="3"/>')
    text(56, 14, "this tool, with its error bar"), text(246, 14, "USGS map")
    for n, (way, title) in enumerate(((1, "How far north the west side jumped"), (0, "How far west the west side jumped"))):
        top = 56 + n * (high + 44)
        y = lambda v: top + high - (v + 1.5) / 6.5 * high
        text(left, top - 10, title, ' class="title"')
        for v in range(-1, 6):
            out.append(f'<line class="{"zero" if v == 0 else "grid"}" x1="{left}" x2="{left + wide}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
            if v % 2 == 0:
                text(left - 8, y(v) + 4, f"{v} m", ' text-anchor="end"')
        for i in np.flatnonzero(said[:, way]):
            out.append(f'<line class="bar" x1="{x(km[i]):.1f}" x2="{x(km[i]):.1f}" y1="{y(-moved[i, way] - bars[i, way]):.1f}" y2="{y(-moved[i, way] + bars[i, way]):.1f}"/>')
        for name, r, those, values in (("ours", 3, said, moved), ("usgs", 2.3, np.isfinite(theirs), theirs)):
            for i in np.flatnonzero(those[:, way]):
                out.append(f'<circle class="{name}" cx="{x(km[i]):.1f}" cy="{y(-values[i, way]):.1f}" r="{r}"/>')
    low = 56 + 2 * high + 44
    for v in range(0, 11, 2):
        text(x(v), low + 18, f"{v} km", ' text-anchor="middle"')
    return (f'<svg viewBox="0 0 420 {low + 24}" role="img" aria-label="Jumps along the fault: this tool beside the US Geological Survey map, north and west">'
            + "".join(out) + "</svg>")


def main() -> None:
    km, moved, bars, said, theirs, along, start = saved()
    field = field_slips(bounds(AREA)[1:])
    field_km = (field[:, :2] @ along - start) / 1000
    end = np.ceil(km.max())

    x = lambda v: LEFT + v / end * WIDE
    out = []
    text = lambda at_x, at_y, words, color=SOFT, size=13, more="": out.append(
        f'<text x="{at_x:.1f}" y="{at_y:.1f}" fill="{color}" font-size="{size}" {more}>{words}</text>')
    dot = lambda at_x, at_y, r, color, more="": out.append(f'<circle cx="{at_x:.1f}" cy="{at_y:.1f}" r="{r}" fill="{color}" {more}/>')

    def panel(n, title, least, most):
        top = TOP + n * (HIGH + GAP)
        y = lambda v: top + HIGH - (v - least) / (most - least) * HIGH
        text(LEFT, top - 14, title, INK, 15)
        for v in range(least, most + 1):
            out.append(f'<line x1="{LEFT}" x2="{LEFT + WIDE}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{SOFT if v == 0 else GRID}"/>')
            text(LEFT - 10, y(v) + 4, f"{v} m".replace("-", "\u2212"), more='text-anchor="end"')
        return y

    text(LEFT, 30, "Jump across the fault: ours beside the US Geological Survey map", INK, 19)
    for at_x, color, words in ((LEFT, OURS, "ours, with its error bar"), (LEFT + 210, USGS, "USGS map"), (LEFT + 330, FIELD, "measured on foot at the crack (bottom chart)")):
        dot(at_x + 6, 55, 5, color)
        text(at_x + 18, 60, words)
    for n, (way, title, least, most) in enumerate(((1, "Northward jump of the west side", 0, 5), (0, "Westward jump of the west side", -1, 5))):
        y = panel(n, title, least, most)
        for i in np.flatnonzero(said[:, way]):
            lo, hi = (-moved[i, way] + s * bars[i, way] for s in (-1, 1))
            out.append(f'<line x1="{x(km[i]):.1f}" x2="{x(km[i]):.1f}" y1="{y(lo):.1f}" y2="{y(hi):.1f}" stroke="{OURS}" stroke-width="2" stroke-opacity="0.5"/>')
            dot(x(km[i]), y(-moved[i, way]), 4.5, OURS, f'stroke="{BACK}" stroke-width="1"')
        for i in np.flatnonzero(np.isfinite(theirs[:, way])):
            dot(x(km[i]), y(-theirs[i, way]), 3.5, USGS, f'stroke="{BACK}" stroke-width="1"')
    y = panel(2, "Slip along the fault, where both directions have an answer", 0, 6)
    for a, b in zip(field_km, field[:, 2]):
        if 0 <= a <= end:
            dot(x(a), y(b), 3, FIELD, 'fill-opacity="0.75"')
    for i in np.flatnonzero(said.all(1)):
        dot(x(km[i]), y(moved[i] * [1, -1] @ along), 4.5, OURS, f'stroke="{BACK}" stroke-width="1"')
    for i in np.flatnonzero(np.isfinite(theirs).all(1)):
        dot(x(km[i]), y(theirs[i] * [1, -1] @ along), 3.5, USGS, f'stroke="{BACK}" stroke-width="1"')
    floor = TOP + 2 * (HIGH + GAP) + HIGH
    for v in range(int(end) + 1):
        text(x(v), floor + 22, f"{v}", more='text-anchor="middle"')
    text(LEFT + WIDE / 2, floor + 44, "kilometers along the fault, from south-east to north-west", more='text-anchor="middle"')
    w, h = LEFT + WIDE + 24, floor + 60
    OUT.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="system-ui, Segoe UI, sans-serif">'
                   f'<rect width="{w}" height="{h}" fill="{BACK}"/>' + "\n".join(out) + "</svg>\n", encoding="utf8", newline="\n")
    slip = field[:, 2][(field_km >= 0) & (field_km <= end)]
    print(OUT, f"field slips drawn {len(slip)}, largest {slip.max():.2f} m; field over 6 m {np.sum(slip > 6)}; our largest {-moved[said[:, 1], 1].min():.2f} m north")


if __name__ == "__main__":
    main()
