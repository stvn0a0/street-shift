# Gate B2: do bars that check themselves on still ground hold?

Version 1's bars missed twice (`gate-b.md`). This is an openly labeled second version, tested on hills it has never seen.

**Method:** a small regression sizes the east-west and north-south bars. Then the tool measures still ground around a 1.5 km square, in the same two photos, and widens the bars until 90% of those answers are right. It never goes narrower than the usual width. The south side is left out, because the real slide has the sea there.

## Pass lines, fixed before any run (2026-12-23)
**Go-on check, on the 15 old hills, each scored by a tool that never saw it:**
- 85 to 95% right on average, with each hill counting the same
- at least 13 of 15 hills at 80% or more
- at least 40% of patches answered on average

If it misses, I stop and show you before downloading anything. A pass here is a little flattering, because the idea was picked on these hills.

**Gate B2, once, on 12 new hills:**
- 85 to 95% right on average, with each hill counting the same
- at least 10 of 12 hills at 80% or more
- at least 40% of patches answered on average

A hill where the tool refuses everything counts as under 80% and is left out of the average for "right", but counts as 0% answered.


## The go-on check: a narrow pass

89.9% right on average, 13 of 15 hills at 80% or more (13 needed), 41.1% of patches answered (40% needed). On the same squares, the usual bars alone had 86.2% right and 11 of 15 hills, and version 1's repaired bars 83.4% and 10 of 15. So the check on still ground helps, at the cost of about four points of answers. (`python -m eval.gate_b2 old`, output in `results/gate-b2-old.txt`)

**La Canada foothills was the worst, at 58%.** In the quick tries it had 99%. The two photos disagree in a curved way across that area, about 0.9 m east-west in the middle, and the ground on the other three sides doesn't show it. With the tilt fitted on all the ground, the middle included, it would be 94%, but on a real slide the middle can't be used. This isn't a bug, so nothing was changed. (`python -m eval.looks.why_la_canada`)

## Odds, written before downloading the new hills

Drawing 12 hills at random from these 15 results, the average passes 89% of the time, the 10-of-12 line 79%, the 40% answered line 58%, and **all three together 44%**. The plan's higher odds (74 to 96%) covered only the 10-of-12 line. No line was changed because of this.

## Frozen

The rule and the usual width (3.2) come from all 15 used hills and are in `results/bars-v2.json`. Tag: `gate-b2-frozen`.
