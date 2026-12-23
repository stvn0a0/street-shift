"""After gate B2, not a test: does checking on still ground beat just making every bar wider? python -m eval.looks.fair_comparison"""

import numpy as np

from eval.gate_b2 import gate_b2, judge_hill, line, usual_scale
from eval.set_bars import mixed_table
from streetshift.areas import USED
from streetshift.bars import answer
from streetshift.dataset import join

hills = [join([mixed_table(a.name)]) for a in USED]
usuals = [usual_scale(hills[:i] + hills[i + 1 :]) for i in range(len(hills))]
judged = [judge_hill(t, rule, usual) for t, (usual, rule) in zip(hills, usuals)]
tables = [j.table for j in judged]
print(line("checked on still ground", gate_b2(tables, [j.answers for j in judged], 13)))
for wider in (0, 0.025, 0.05, 0.075, 0.1, 0.125):
    print(line(f"usual width, {wider:.1%} wider", gate_b2(tables, [answer(t, rule, usual * (1 + wider)) for t, (usual, rule) in zip(tables, usuals)], 13)))
