"""Gate B: are the error bars right on hills? python -m eval.gate_b (once)"""

from dataclasses import dataclass

import numpy as np

from streetshift.bars import Answers, inside
from streetshift.dataset import Table

LOW, HIGH, AREA_LOW = 0.85, 0.95, 0.80


@dataclass
class ResultB:
    inside: float  # share of the answers whose bars hold the true shift
    by_area: dict[str, float]
    share_answered: float
    passed: bool


def gate_b(tables: list[Table], answers: list[Answers]) -> ResultB:
    right = [inside(t, a)[a.answered] for t, a in zip(tables, answers)]
    by_area = {str(t.area[0]): float(r.mean()) if len(r) else float("nan") for t, r in zip(tables, right)}
    every = np.concatenate(right)
    total = float(every.mean()) if len(every) else float("nan")
    return ResultB(total, by_area, len(every) / sum(map(len, tables)),
                   bool(LOW <= total <= HIGH and all(v >= AREA_LOW for v in by_area.values())))


def interval(tables, answers, n_boot: int = 2000, seed: int = 20261222) -> tuple[float, float]:
    """95% interval of the share inside. Whole 500 m blocks are redrawn, because neighbors fail together."""
    right = np.concatenate([inside(t, a)[a.answered] for t, a in zip(tables, answers)])
    block = np.concatenate([t.block[a.answered] for t, a in zip(tables, answers)])
    _, which = np.unique(block, return_inverse=True)
    hits, sizes = np.bincount(which, right), np.bincount(which)
    draw = np.random.default_rng(seed).integers(0, len(sizes), (n_boot, len(sizes)))
    low, high = np.quantile(hits[draw].sum(1) / sizes[draw].sum(1), [0.025, 0.975])
    return float(low), float(high)


def versions(t: Table) -> np.ndarray:
    """Which made-up version each row belongs to: rows start again at the top of the photo each time."""
    return np.concatenate([[0], np.cumsum(np.diff(t.y.astype(int)) < 0)])


def report(names: list[str], tables: list[Table], rules: dict, train: Table, choice: dict) -> ResultB:
    from streetshift.bars import answer, reasons

    chosen, scale = choice["rule"], choice["scales"][choice["rule"]]
    answers = [answer(t, rules[chosen], scale) for t in tables]
    r, (low, high) = gate_b(tables, answers), interval(tables, answers)
    print(f"## {chosen}, scale {scale:.2f}\ninside {r.inside:.2%} (95% interval {low:.1%} to {high:.1%}), answers {r.share_answered:.1%}"
          f"\nVERDICT: {'PASS' if r.passed else 'MISS'}\n")
    for t, a in zip(tables, answers):
        ok, (east, south) = a.answered, np.median(a.bars[a.answered], axis=0)
        print(f"  {t.area[0]:22s} inside {r.by_area[str(t.area[0])]:.1%} | answers {ok.mean():.1%} | middle bar {east:.2f} m east-west,"
              f" {south:.2f} m north-south | answers over 3 m off {np.mean(t.miss_m[ok] > 3):.1%} | refused, though under 1 m off {np.mean(t.miss_m[~ok] < 1):.0%}")
    print("\nBy kind of ground")
    for kind, which in {"stretched": (0, 1), "stretched and sliding": (2, 3), "sliding": (4, 5), "plain": (6, 7)}.items():
        rows = [np.isin(versions(t), which) for t in tables]
        ok = np.concatenate([a.answered[k] for a, k in zip(answers, rows)])
        right = np.concatenate([inside(t, a)[k] for t, a, k in zip(tables, answers, rows)])
        print(f"  {kind:22s} inside {right[ok].mean():.1%} | answers {ok.mean():.1%}")
    right = np.concatenate([inside(t, a)[a.answered] for t, a in zip(tables, answers)])
    _, which = np.unique(np.concatenate([t.block[a.answered] for t, a in zip(tables, answers)]), return_inverse=True)
    share, size = np.bincount(which, right) / np.bincount(which), np.bincount(which)
    print(f"\nOf {np.sum(size >= 50)} squares of 500 m with 50 or more answers, {np.mean(share[size >= 50] < 0.8):.0%} have under 80% inside")
    why = np.concatenate([np.array(reasons(t, train))[~a.answered] for t, a in zip(tables, answers)])
    print("Why it refused:", ", ".join(f"{n} {c / len(why):.0%}" for n, c in zip(*np.unique(why, return_counts=True))))
    print("\nEvery rule with its own scale, no vote")
    for name, s in choice["scales"].items():
        g = gate_b(tables, [answer(t, rules[name], s) for t in tables])
        print(f"  {name:10s} scale {s:.2f} | inside {g.inside:.1%} | answers {g.share_answered:.1%} | worst area {min(g.by_area.values()):.1%}")
    return r


if __name__ == "__main__":
    import json
    import sys

    from eval.set_bars import CHOICE, fitted_rules, mixed_table
    from streetshift.areas import AREAS

    names = sys.argv[1:] or [a.name for a in AREAS if a.split == "test"]
    rules, train = fitted_rules()
    report(names, [mixed_table(n) for n in names], rules, train, json.loads(CHOICE.read_text()))
