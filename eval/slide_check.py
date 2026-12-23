"""Does the wide-photo method hold on three fresh hills? The real slide's outline, sea and still ground are laid over each hill,
and made-up movement is added inside the outline: python -m eval.slide_check (once)"""

import sys

import numpy as np

from eval.gate_b2 import CHOICE, load
from streetshift.areas import AREAS, Area
from streetshift.early import SEED
from streetshift.fetch import PX, load_area
from streetshift.layout import SHAPE, real_layout, soft_edge
from streetshift.mask import still_ground
from streetshift.nearby import rows
from streetshift.pairs import add_inside
from streetshift.slide import answer_each, measure_grid

AVERAGE, EACH, ANSWERED = 0.85, 0.80, 0.40
VERSIONS = 8
SIZE_WIDE = (5600, 4800)  # meters, the same as the slide photos


def judge(right: list[float], answered: list[float]) -> bool:
    """Whether the north-south answers meet all three lines. A hill with no answers has no share right, and fails."""
    return bool(round(float(np.mean(right)), 9) >= AVERAGE and all(r >= EACH for r in right)
                and round(float(np.mean(answered)), 9) >= ANSWERED)


def wide(area: Area) -> Area:
    return Area(f"{area.name} wide", area.lon, area.lat, "slide", SIZE_WIDE)


def one_hill(area: Area, layout, weight, rule, usual, number: int) -> dict:
    a, b, ok = load_area(area, 2022), load_area(area, 2024), still_ground(area)
    assert a.shape == b.shape == SHAPE
    out = dict(right=[], answered=[], bars=[], error=[], width=[], lost=[])
    for v in range(VERSIONS):
        pair = add_inside(a, b, int(np.random.SeedSequence([SEED, 4, number, v]).generate_state(1)[0]), weight)
        t = measure_grid(pair.a, pair.b)
        inside, still = layout.sort(t.x, t.y)
        usable = ok[t.y, t.x]
        true = pair.true_shift(t.x, t.y) * PX
        known = np.isfinite(true).all(1)
        target, ground = inside & usable & known, still & usable
        r = answer_each(rows(t, target), rows(t, ground), rule, usual)
        error = r.moved_m - true[target]
        out["right"].append(np.abs(error) <= r.bars)
        out["answered"].append(r.answered)
        out["bars"].append(r.bars)
        out["error"].append(error)
        out["width"].append(r.width or np.nan)
        out["lost"].append(1 - known[inside & usable].mean())
    out["still"], out["places"] = int(ground.sum()), int(target.sum())
    return {k: np.concatenate(v) if k in ("right", "answered", "bars", "error") else v for k, v in out.items()}


def share(hill: dict, way: int) -> tuple[float, float]:
    ok = hill["answered"][:, way]
    return (float(hill["right"][ok, way].mean()) if ok.any() else float("nan")), float(ok.mean())


if __name__ == "__main__":
    hills = [wide(a) for a in AREAS if a.split == "reserve"]
    if sys.argv[1:] == ["get"]:
        for h in hills:
            ok = still_ground(h)
            print(h.name, "still", round(float(ok.mean()), 3), [round(float((load_area(h, y) > 0).mean()), 4) for y in (2022, 2024)], flush=True)
        raise SystemExit
    layout = real_layout()
    weight, (rule, usual) = soft_edge(layout.outline, SHAPE), load(CHOICE)
    results = {h.name: one_hill(h, layout, weight, rule, usual, i) for i, h in enumerate(hills)}
    right, answered = zip(*(share(r, 1) for r in results.values()))
    print(f"North-south: right {np.mean(right):.1%} on average, answers {np.mean(answered):.1%}\nVERDICT: {'PASS' if judge(right, answered) else 'MISS'}\n")
    for name, r in results.items():
        print(f"{name}: {r['places']} places in the outline, {r['still']} still places around it, width {np.nanmin(r['width']):.1f} to"
              f" {np.nanmax(r['width']):.1f}, no known truth for {np.mean(r['lost']):.0%}")
        for way, label in ((1, "north-south"), (0, "east-west, no vote")):
            ok = r["answered"][:, way]
            s, n = share(r, way)
            print(f"  {label:19s} right {s:.1%} | answers {n:.1%} | middle bar {np.median(r['bars'][ok, way]):.2f} m | middle error {np.median(np.abs(r['error'][ok, way])):.2f} m"
                  f" | answers over 1 m off {np.mean(np.abs(r['error'][ok, way]) > 1):.1%}")
        ok = r["answered"].all(1)
        print(f"  {'both, no vote':19s} right {r['right'][ok].all(1).mean():.1%} | answers {ok.mean():.1%}")
