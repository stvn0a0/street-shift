"""Hindsight checks after gate A. None of these change a verdict. python -m eval.after_gate_a"""

from dataclasses import replace

import numpy as np

from eval.early_look import RUNS, TRAIN
from eval.gate_a import gate, p90_kept
from eval.retry import RETRY_TRAIN, SPARE
from eval.retry import RUNS as RETRY_RUNS
from streetshift.areas import AREAS
from streetshift.dataset import join
from streetshift.early import scoring_table, training_tables
from streetshift.net import NetJudge
from streetshift.rivals import RIVALS, Trees


def no_photos(t):
    """The same table with both photo patches painted one flat gray."""
    gray = np.full(t.patch_a.shape, 128, np.uint8)
    return replace(t, patch_a=gray, patch_b=gray)


def pool(tables, judge):
    return np.concatenate([judge.risk(t) for t in tables])


def check(title, names, train, runs):
    tables, columns = [scoring_table(n) for n in names], join(training_tables(train))
    miss, block = (np.concatenate([getattr(t, k) for t in tables]) for k in ("miss_m", "block"))
    rules = {n: pool(tables, make().fit(columns)) for n, make in RIVALS.items()}
    trees = pool(tables, Trees().fit(columns))
    gray = [no_photos(t) for t in tables]
    print(f"\n## {title}")
    for p in sorted(runs.glob("seed*.pt")):
        judge = NetJudge(p)
        risk, blind = pool(tables, judge), pool(gray, judge)
        r = gate(miss, block, {"trees": trees}, risk, n_boot=500)
        print(f"  network {p.stem[4:]}: {p90_kept(miss, risk):.3f} m, with the photos hidden {p90_kept(miss, blind):.3f} m"
              f" | against trees {r.gain:.1%} ({r.low:.1%} to {r.high:.1%})", flush=True)
    return tables, miss, block, rules


if __name__ == "__main__":
    check("Gate A, four areas", [a.name for a in AREAS if a.split == "test"], TRAIN, RUNS)
    tables, miss, block, rules = check("Retry, two areas", SPARE, RETRY_TRAIN, RETRY_RUNS)
    for t in tables:
        sure = t.ratio > 1.5
        print(f"  {t.area[0]}: {np.mean(t.miss_m[sure] > 3):.1%} of matches with a clear peak miss by over 3 m")
    risk = pool(tables, NetJudge(RETRY_RUNS / "seed2.pt"))
    x, area = (np.concatenate([getattr(t, k) for t in tables]) for k in ("x", "area"))
    keep = ~((area == "Santa Cruz foothills") & (x < 0.35 * 5000))
    r = gate(miss[keep], block[keep], {n: v[keep] for n, v in rules.items()}, risk[keep], n_boot=500)
    print(f"  without the western 35% of Santa Cruz: network 2 is {r.gain:.1%} better than {r.rival} ({r.low:.1%} to {r.high:.1%})")
