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

## Result: MISS, because the bars are too wide

Run once, on 2026-12-23. **96.4% of answers were right (95% interval 95.0 to 97.7%). The line allowed 95% at most.** The other two lines were met: 12 of 12 hills were at 80% or more (10 needed), with the worst at 91.5%, and 53.7% of patches were answered (40% needed).

| Hill | Right | Answered |
|---|---|---|
| Glendora foothills | 95.5% | 38.0% |
| Chino Hills | 92.8% | 29.8% |
| Ojai hills | 96.4% | 82.5% |
| Carpinteria foothills | 91.5% | 25.2% |
| Poway hills | 99.1% | 83.0% |
| Simi Valley hills | 99.5% | 63.7% |
| Morro Bay hills | 99.6% | 41.8% |
| Los Gatos foothills | 95.3% | 74.8% |
| Oakland hills | 96.9% | 63.4% |
| Mill Valley hills | 98.9% | 89.8% |
| Fremont hills | 95.8% | 26.4% |
| Monterey hills | 95.1% | 25.5% |

This is the safer way to miss: the tool said it was less sure than it needed to be. But bars that are too wide also throw away answers, which is why the line had a top.

**These hills were easier than the old ones, and that matters more than the miss.** On the same squares:

| Bars | Right | Hills at 80% or more | Answered |
|---|---|---|---|
| Version 2 | 96.4% | 12 of 12 | 53.7% |
| Version 2 without the check on still ground | 95.7% | 12 of 12 | 54.7% |
| Version 1, repaired | 92.6% | 11 of 12 | 55.6% |

- **Version 1's repaired bars would have met all three lines here,** after missing on two other hills. So the hills a tool is tested on can decide the verdict.
- **The check on still ground can't take credit here.** It changed the width on only one hill, Carpinteria. On the 15 older hills, which include harder ones, it helped more (89.9% against 86.2%), but those hills were used to pick the idea.

## What can be said

- On 12 hills it had never seen, 96% of version 2's answers were right, and at least 91% on every one. It answered 54% of patches.
- On the 15 older hills, each left out in turn, it was 90%, with two hills at 58% and 73%. A hard hill can still fool it.
- So the page shows these measured numbers next to an answer. It doesn't promise 90% for every hill.
- There is no repair round. The bars stay as frozen, and narrowing them now to land under 95% would be fitting to the test.

## Two short looks, no vote

**What causes the errors? No single thing.** A second, plainer matcher was run on the same photos of the 15 old hills. Of the errors of 1 to 5 m, it made the same one 37% of the time (average over hills), against about 10% by chance. In Santa Cruz it was 91%, which points to the photos or the ground there. In Ventura it was 9%, which points to the matching. Both matchers see the same shadows and leaning trees, so agreement can't separate those from a misplaced photo. (`results/same-mistake.txt`)

**Is there enough still ground around the real slide? Mostly.** The state map alone would have counted much moving ground as still. After also leaving out the city's outlines of the moving area plus 150 m, 25 of 30 squares over the slide have the 500 still patches needed. The five that don't are near the shore, and the tool would refuse them. (`results/slide-ground.txt`)
