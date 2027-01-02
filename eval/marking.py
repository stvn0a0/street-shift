"""Can a person tell which matches to trust? Build: python -m eval.marking build. Score: python -m eval.marking score "1T 2D ..." """

import base64
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from streetshift.dataset import Table

EACH, GOOD_M, BAD_M, SEED = 30, 1.0, 2.0, 20261223
PAGE, KEY = Path("runs/marking/trust-or-not.html"), Path("runs/marking/key.json")


def choose(tables: list[Table]) -> list[tuple[int, int]]:
    """30 matches under 1 m off and 30 over 2 m off, spread over the areas, shuffled. (table, row) pairs."""
    rng, picks = np.random.default_rng(SEED), []
    for wanted in (lambda t: t.miss_m < GOOD_M, lambda t: t.miss_m > BAD_M):
        share = [EACH // len(tables) + (k < EACH % len(tables)) for k in range(len(tables))]
        for k, (t, n) in enumerate(zip(tables, share)):
            _, first = np.unique(np.stack([t.x, t.y]), axis=1, return_index=True)  # each place once
            rows = np.intersect1d(first, np.flatnonzero(wanted(t) & ~t.blank))
            picks += [(k, int(i)) for i in rng.choice(rows, n, replace=False)]
    return [picks[i] for i in rng.permutation(len(picks))]


def picture(patch: np.ndarray) -> str:
    low, high = np.percentile(patch, [1, 99])  # stretched, so dark photos can be read
    clear = np.clip((patch.astype(float) - low) / max(high - low, 1) * 255, 0, 255).astype(np.uint8)
    out = io.BytesIO()
    Image.fromarray(clear).save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def build_page(tables: list[Table], page: Path = PAGE, key: Path = KEY) -> tuple[Path, Path]:
    picks = choose(tables)
    pairs = [[picture(tables[k].patch_a[i]), picture(tables[k].patch_b[i])] for k, i in picks]
    page.parent.mkdir(parents=True, exist_ok=True)
    template = (Path(__file__).parent / "marking.html").read_text(encoding="utf8")
    page.write_text(template.replace("/*PAIRS*/[]", json.dumps(pairs)), encoding="utf8")
    key.write_text(json.dumps([dict(area=str(tables[k].area[i]), row=i, miss_m=round(float(tables[k].miss_m[i]), 3)) for k, i in picks]))
    return page, key


def read_answers(text: str) -> dict[int, bool]:
    """'1T 2D' -> {1: True, 2: False}. If a pair appears twice, the later one counts."""
    return {int(n): mark.upper() == "T" for n, mark in re.findall(r"\b(\d{1,2})\s*([TD])\b", text, re.I)}


def score(text: str, key: list[dict]) -> dict:
    marks = {n: m for n, m in read_answers(text).items() if 1 <= n <= len(key)}
    if not marks:
        raise ValueError("no answers found: expected something like 1T 2D 3T")
    good = {n: key[n - 1]["miss_m"] < GOOD_M for n in marks}
    return dict(marked=len(marks), right=sum(marks[n] == good[n] for n in marks),
                good_trusted=sum(marks[n] and good[n] for n in marks), bad_trusted=sum(marks[n] and not good[n] for n in marks))


def same_count(risk: np.ndarray, marks: dict[int, bool]) -> str:
    """The rule's answers on the marked pairs if it trusts as many as the person did, safest first."""
    pairs = sorted(marks)
    safest = sorted(pairs, key=lambda n: risk[n - 1])[: sum(marks.values())]
    return " ".join(f"{n}{'T' if n in safest else 'D'}" for n in pairs)


if __name__ == "__main__":
    if sys.argv[1:] != ["build"] and not (len(sys.argv) == 3 and sys.argv[1] == "score"):
        raise SystemExit(__doc__)
    from eval.set_bars import fitted_rules
    from streetshift.areas import AREAS
    from streetshift.bars import answer
    from streetshift.early import scoring_table

    names = [a.name for a in AREAS if a.split == "test"]
    tables = [scoring_table(n) for n in names]
    if sys.argv[1] == "build":
        print(*build_page(tables))
    else:
        key, choice = json.loads(KEY.read_text()), json.loads(Path("docs/results/bars-repaired.json").read_text())
        rule = fitted_rules()[0][choice["rule"]]
        said = {n: answer(t, rule, choice["scales"][choice["rule"]]).answered for n, t in zip(names, tables)}
        risks = {n: rule.risk(t) for n, t in zip(names, tables)}
        done = {n: m for n, m in read_answers(sys.argv[2]).items() if 1 <= n <= len(key)}
        print("you:                                        ", score(sys.argv[2], key))
        print("the rule, trusting as many pairs as you did:", score(same_count(np.array([risks[k["area"]][k["row"]] for k in key]), done), key))
        print("the rule, as it answers or refuses:         ", score(" ".join(f"{i}{'T' if said[k['area']][k['row']] else 'D'}" for i, k in enumerate(key, 1) if i in done), key))
        print("The rule's bars were set with these four areas included, which helps it a little.")
