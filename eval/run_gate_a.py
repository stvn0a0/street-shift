"""The real test: python -m eval.run_gate_a "Malibu hills" ... Only the trees decide; everything else is reported."""

import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from eval.early_look import RUNS, TRAIN
from eval.gate_a import KEEP, gate, p90_kept
from eval.matchers import other_errors
from streetshift.dataset import build, join
from streetshift.early import BY_NAME, SEED, scoring_table, training_tables
from streetshift.net import NetJudge
from streetshift.rivals import RIVALS, Trees

YEARS = (2022, 2024)


def show(title: str, tables: list, rules: dict, models: dict, n_boot: int = 2000):
    miss = np.concatenate([t.miss_m for t in tables])
    block = np.concatenate([t.block for t in tables])
    ask = lambda judge: np.concatenate([judge.risk(t) for t in tables])
    risks, answers = {n: ask(j) for n, j in rules.items()}, {n: ask(j) for n, j in models.items()}
    print(f"\n## {title}: {len(miss)} matches, 90% miss of all of them {np.percentile(miss, 90):.2f} m")
    for name, risk in ({**risks, **answers, "perfect": miss}).items():
        print(f"  {name:12s}" + "".join(f"{p90_kept(miss, risk, k):8.3f} ({k:.0%})" for k in (0.4, KEEP, 0.8)))
    results = {n: gate(miss, block, risks, r, n_boot=n_boot) for n, r in answers.items()}
    for n, r in results.items():
        print(f"  {n}: {r.gain:.1%} better than {r.rival}, 95% interval {r.low:.1%} to {r.high:.1%}", flush=True)
    return results, miss, answers


def examples(tables: list, risk: np.ndarray, miss: np.ndarray, out: Path) -> None:
    """Three matches picked by rule, not by hand: typical kept, typical refused with a big miss, worst kept."""
    order = np.argsort(risk, kind="stable")
    kept, refused = order[: round(KEEP * len(risk))], order[round(KEEP * len(risk)) :]
    picks = {"kept": kept[len(kept) // 2], "refused": next(i for i in refused[::-1] if miss[i] > 3),
             "wrong": kept[miss[kept].argmax()]}
    ends, rows = np.cumsum([len(t) for t in tables]), []
    for name, i in picks.items():
        k = int(np.searchsorted(ends, i, side="right"))
        t, j = tables[k], int(i - (ends[k] - len(tables[k])))
        rows.append(np.hstack([t.patch_a[j], np.full((128, 8), 255, np.uint8), t.patch_b[j]]))
        print(f"  {name}: {t.area[j]} x {t.x[j]} y {t.y[j]}, miss {miss[i]:.2f} m, more trusted than {np.mean(risk > risk[i]):.0%} of matches")
    Image.fromarray(np.vstack(rows)).resize((264 * 3, 384 * 3), Image.Resampling.NEAREST).save(out)


def report(names, rules: dict, models: dict, entry: str, picture: Path) -> None:
    """Every table of the real test. Only the entry decides."""
    tables = [scoring_table(n) for n in names]
    results, miss, answers = show("ALL AREAS, the deciding table", tables, rules, models)
    print(f"\nVERDICT ({entry}): {'PASS' if results[entry].passed else 'MISS'}")
    examples(tables, answers[entry], miss, picture)
    for n, t in zip(names, tables):
        show(n, [t], rules, models, n_boot=300)
    bent = [build(BY_NAME[n], YEARS, 2, 1.0, SEED) for n in names]
    show("Stretched and turned ground", bent, rules, models, n_boot=300)

    sliding = [scoring_table(n, sliding=True) for n in names]
    show("Made-up sliding ground", sliding, rules, models, n_boot=300)

    print("\n## Matching error with no refusing: median, 90%, share over 1 m")
    for title, group, how in (("one shift", tables, {}), ("stretched", bent, dict(deform=True)), ("sliding", sliding, dict(slide=True))):
        others = [other_errors(BY_NAME[n], t, YEARS, 2, SEED, **how) for n, t in zip(names, group)]
        ours = np.concatenate([t.miss_m for t in group])
        for name in ("ours", *others[0]):
            e = ours if name == "ours" else np.concatenate([o[name] for o in others])
            print(f"  {title:10s} {name:18s} {np.median(e):.2f} m  {np.percentile(e, 90):.2f} m  {np.mean(e > 1):.0%}", flush=True)


if __name__ == "__main__":
    names = sys.argv[1:]
    columns = join(training_tables(TRAIN))
    rules = {name: make().fit(columns) for name, make in RIVALS.items()}
    trees = Trees().fit(columns)
    mark = hashlib.sha256(trees.risk(scoring_table("Laguna Beach hills")).round(6).tobytes()).hexdigest()[:16]
    print("trees fingerprint", mark)
    models = {"trees": trees} | {f"network {p.stem[4:]}": NetJudge(p) for p in sorted(RUNS.glob("seed*.pt"))}
    report(names, rules, models, "trees", Path("runs") / "gate_a_examples.png")
