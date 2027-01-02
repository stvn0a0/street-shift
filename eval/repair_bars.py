"""Gate B's one repair: set the bars on all 13 used areas, each counting the same.

Set: python -m eval.repair_bars set. Score on the spare areas, once: python -m eval.repair_bars score
"""

import json
import sys
from pathlib import Path

import numpy as np

from eval.gate_b import report
from eval.set_bars import CANDIDATES, fitted_rules, mixed_table, pick
from streetshift.areas import AREAS, USED
from streetshift.bars import answer, coverage, find_even_scale

CHOICE = Path("docs/results/bars-repaired.json")

if __name__ == "__main__":
    if sys.argv[1:] not in (["set"], ["score"]):
        raise SystemExit(__doc__)
    rules, train = fitted_rules()
    if sys.argv[1] == "set":
        tables = [mixed_table(a.name) for a in USED if a.split != "spare"]
        scales, shares = {}, {}
        for name in ("peak", *CANDIDATES):
            scales[name] = find_even_scale(tables, rules[name])
            answers = [answer(t, rules[name], scales[name]) for t in tables]
            shares[name] = float(np.mean([a.answered.mean() for a in answers]))
            each = [coverage(t, a) for t, a in zip(tables, answers)]
            print(f"  {name:10s} scale {scales[name]:.2f} | answers {shares[name]:.1%} | inside {np.mean(each):.1%}, worst area {min(each):.1%}")
        CHOICE.write_text(json.dumps(dict(rule=pick(shares), scales=scales), indent=1) + "\n")
        print("chosen:", pick(shares))
    elif sys.argv[1] == "score":
        names = [a.name for a in AREAS if a.split == "spare"]
        report(names, [mixed_table(n) for n in names], rules, train, json.loads(CHOICE.read_text()))
