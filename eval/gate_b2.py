"""Gate B2: do bars that check themselves on still ground hold on hills the tool has never seen?

Go-on check on the 15 used hills: python -m eval.gate_b2 old
Fit on all 15 and save, before any new photo: python -m eval.gate_b2 freeze
The score on the 12 new hills, once: python -m eval.gate_b2 new
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from streetshift.bars import PROMISE, Answers, answer, inside
from streetshift.dataset import Table, join, versions
from streetshift.nearby import WIDTHS, TwoWay, level, nearby_scale, rows, shares, split_ground, why_not

LOW, HIGH, HILL_LOW, MIN_SHARE = 0.85, 0.95, 0.80, 0.40
HILLS_OLD, HILLS_NEW = 13, 10  # of 15 and of 12
CHOICE = Path("docs/results/bars-v2.json")
KINDS = {"stretched": (0, 1), "stretched and sliding": (2, 3), "sliding": (4, 5), "plain": (6, 7)}


@dataclass
class ResultB2:
    inside: float  # average over hills of the share of answers that are right
    by_area: dict[str, float]  # NaN where everything was refused
    share_answered: float  # average over hills, 0 where everything was refused
    hills_ok: int
    passed: bool


@dataclass
class Judged:
    table: Table  # the middle square only
    answers: Answers
    scale: float | None  # None: the whole hill was refused
    reason: str = ""


def gate_b2(tables: list[Table], answers: list[Answers], hills_needed: int) -> ResultB2:
    right = [inside(t, a)[a.answered] for t, a in zip(tables, answers)]
    by_area = {str(t.area[0]): float(r.mean()) if len(r) else float("nan") for t, r in zip(tables, right)}
    given = [v for v in by_area.values() if not np.isnan(v)]
    total = float(np.mean(given)) if given else float("nan")
    share = float(np.mean([a.answered.mean() for a in answers]))
    ok = sum(v >= HILL_LOW for v in given)
    return ResultB2(total, by_area, share, ok,
                    bool(LOW <= round(total, 9) <= HIGH and ok >= hills_needed and round(share, 9) >= MIN_SHARE))


def usual_scale(tables: list[Table]) -> tuple[float, TwoWay]:
    """The width that keeps the promise on average, each hill judged by a rule fitted on the others. And the rule from all."""
    curves = [shares(t, TwoWay().fit(tables[:i] + tables[i + 1 :]))[:, 0] for i, t in enumerate(tables)]
    fine = np.flatnonzero(np.mean(curves, 0) >= PROMISE)
    if not len(fine):
        raise ValueError(f"no width up to {WIDTHS[-1]} puts {PROMISE:.0%} of the answers inside")
    return float(WIDTHS[fine[0]]), TwoWay().fit(tables)


def judge_hill(t: Table, rule: TwoWay, usual: float) -> Judged:
    middle, ring = split_ground(t)
    t = level(t, ring)
    still, square = rows(t, ring), rows(t, middle)
    scale = nearby_scale(still, rule, usual)
    if scale is None:
        return Judged(square, Answers(np.full((len(square), 2), np.inf), np.zeros(len(square), bool)), None,
                      why_not(still) or "even the still ground is measured too badly here")
    return Judged(square, answer(square, rule, scale), scale)


def save(path: Path, rule: TwoWay, usual: float) -> None:
    path.write_text(json.dumps(dict(usual=usual, **{k: v.tolist() for k, v in vars(rule).items()}), indent=1) + "\n")


def load(path: Path) -> tuple[TwoWay, float]:
    kept, rule = json.loads(path.read_text()), TwoWay()
    usual = kept.pop("usual")
    vars(rule).update({k: np.array(v) for k, v in kept.items()})
    return rule, usual


def interval(shares_right: list[float], n_boot: int = 10_000, seed: int = 20261222) -> tuple[float, float]:
    """95% interval of the average, redrawing whole hills."""
    v = np.array([s for s in shares_right if not np.isnan(s)])
    if not len(v):
        return float("nan"), float("nan")
    low, high = np.quantile(v[np.random.default_rng(seed).integers(0, len(v), (n_boot, len(v)))].mean(1), [0.025, 0.975])
    return float(low), float(high)


def line(name: str, r: ResultB2) -> str:
    if np.isnan(r.inside):
        return f"{name:34s} every hill refused"
    return (f"{name:34s} right {r.inside:.1%} | answers {r.share_answered:.1%} | hills at 80% or more {r.hills_ok} of {len(r.by_area)}"
            f" | worst {np.nanmin(list(r.by_area.values())):.1%}")


def report(judged: list[Judged], usuals: list[tuple[TwoWay, float]], hills_needed: int) -> ResultB2:
    from eval.set_bars import fitted_rules

    tables = [j.table for j in judged]
    r = gate_b2(tables, [j.answers for j in judged], hills_needed)
    low, high = interval(list(r.by_area.values()))
    print(f"right {r.inside:.2%} (95% interval {low:.1%} to {high:.1%}), answers {r.share_answered:.1%}, "
          f"{r.hills_ok} of {len(judged)} hills at 80% or more (needed {hills_needed})\nVERDICT: {'PASS' if r.passed else 'MISS'}\n")
    for j, (_, usual) in zip(judged, usuals):
        name, ok = str(j.table.area[0]), j.answers.answered
        if j.scale is None or not ok.any():
            print(f"  {name:24s} refused: {j.reason or 'no patch had bars narrow enough'}")
            continue
        east, south = np.median(j.answers.bars[ok], axis=0)
        print(f"  {name:24s} right {r.by_area[name]:.1%} | answers {ok.mean():.1%} | width {j.scale:.1f} (usual {usual:.1f}) | middle bar"
              f" {east:.2f} m east-west, {south:.2f} m north-south | answers over 3 m off {np.mean(j.table.miss_m[ok] > 3):.1%}")
    print("\nNo vote, same squares")
    print(" ", line("usual bars alone", gate_b2(tables, [answer(t, rule, s) for t, (rule, s) in zip(tables, usuals)], hills_needed)))
    old, first = json.loads(Path("docs/results/bars-repaired.json").read_text()), fitted_rules()[0]
    print(" ", line("version 1, repaired", gate_b2(tables, [answer(t, first[old["rule"]], old["scales"][old["rule"]]) for t in tables], hills_needed)))
    for kind, which in KINDS.items():
        keep = [np.isin(versions(t), which) for t in tables]
        part = gate_b2([rows(t, k) for t, k in zip(tables, keep)],
                       [Answers(j.answers.bars[k], j.answers.answered[k]) for j, k in zip(judged, keep)], hills_needed)
        print(" ", line(f"only {kind} ground", part))
    return r


if __name__ == "__main__":
    if sys.argv[1:] not in (["old"], ["freeze"], ["new"]):
        raise SystemExit(__doc__)
    from eval.set_bars import mixed_table
    from streetshift.areas import AREAS, USED

    small = lambda areas: [join([mixed_table(a.name)]) for a in areas]
    if sys.argv[1] == "old":
        tables = small(USED)
        usuals = []
        for i in range(len(tables)):
            usual, rule = usual_scale(tables[:i] + tables[i + 1 :])
            usuals.append((rule, usual))
        report([judge_hill(t, rule, usual) for t, (rule, usual) in zip(tables, usuals)], usuals, HILLS_OLD)
    elif sys.argv[1] == "freeze":
        usual, rule = usual_scale(small(USED))
        save(CHOICE, rule, usual)
        print(f"usual width {usual:.1f}, saved to {CHOICE}")
    elif sys.argv[1] == "new":
        rule, usual = load(CHOICE)
        tables = small([a for a in AREAS if a.split == "new"])
        report([judge_hill(t, rule, usual) for t in tables], [(rule, usual)] * len(tables), HILLS_NEW)
