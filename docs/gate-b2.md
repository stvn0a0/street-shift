# Gate B2: do bars that check themselves on still ground hold?

*An independent review reproduced every score. It also corrected several explanations below, marked where it did.*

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

89.9% right on average, 13 of 15 hills at 80% or more (13 needed), 41.1% of patches answered (40% needed). On the same squares, the usual bars alone had 86.2% right and 11 of 15 hills, and version 1's repaired bars 83.4% and 10 of 15. (`python -m eval.gate_b2 old`, output in `results/gate-b2-old.txt`)

**Most of that gain comes from wider bars in general.** *(Corrected after review: this first said the check on still ground helps.)* Making every hill's usual bars 7.5% wider answers just as many patches (41.2%) and gives 88.5% right with 13 of 15 hills. So the check itself adds about 1.4 points and no hills. It does widen the right hills: Malibu went from 58% to 73%. (`results/fair-comparison.txt`)

**La Canada foothills was the worst, at 58%.** In the quick tries it had 99%. *(Corrected after review: this first blamed a curve.)* Between the 2022 and 2024 photos, the east-west leftover jumps twice, from about +0.7 m to -0.4 m and back to +0.6 m, each time within a few patches. So the area falls into three strips. The square sits on the middle strip, and nearly all the still ground to its west and east is on the other two. A tilt can't follow a step. The review found the same steps in the 2020 to 2022 pair, which points to the 2022 photo. What the strips are isn't known. This isn't a bug in the tool, so nothing was changed before the test. (`python -m eval.looks.why_la_canada`)

## Odds, written before downloading the new hills

Drawing 12 hills at random from these 15 results, where a hill can be drawn twice, the average passes 89% of the time, the 10-of-12 line 79%, the 40% answered line 58%, and **all three together 44%**. The plan's higher odds (74 to 96%) covered only the 10-of-12 line. No line was changed because of this.

## Frozen

The rule and the usual width (3.2) come from all 15 used hills and are in `results/bars-v2.json`. Tag: `gate-b2-frozen`.

## Result: MISS, over the top of the line

Run once, on 2026-12-23. **96.4% of answers were right (95% interval 94.95 to 97.7%). The line allowed 95% at most.** The other two lines were met: 12 of 12 hills were at 80% or more (10 needed), with the worst at 91.5%, and 53.7% of patches were answered (40% needed).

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

This is the safer way to miss: on these hills, the bars were wider than they needed to be. But bars that are too wide also throw away answers, which is why the line had a top.

**These hills were easier than the old ones, and that matters more than the miss.** The interval just reaches the line, so "the bars are too wide" can't be told apart from "these hills are easy". Seven of the 12 also share both photo dates with a hill the rule learned from, so they aren't fully separate samples. On the same squares:

| Bars | Right | Hills at 80% or more | Answered |
|---|---|---|---|
| Version 2 | 96.4% | 12 of 12 | 53.7% |
| Version 2 without the check on still ground | 95.7% | 12 of 12 | 54.7% |
| Version 1, repaired | 92.6% | 11 of 12 | 55.6% |

- **Version 1's repaired bars would have met all three lines here,** after missing on two other hills. So the hills a tool is tested on can decide the verdict.
- **The check on still ground can't take credit here.** It changed the width on only one hill, Carpinteria. On the 15 older hills, which include harder ones, it adds a little (see above), but those hills were used to pick the idea.

## What can be said

- On 12 still hills it had never seen, with made-up movement added, 96% of version 2's answers were right, and at least 91% on every one. It answered 54% of patches. This says nothing yet about the real slide.
- On the 15 older hills, each left out in turn, it was 90% while answering 41% of patches, with two hills at 58% and 73%. A hard hill can still fool it.
- When there is a page, it should show these measured numbers next to an answer, and not promise 90% for every hill.
- There is no repair round. The bars stay as frozen, and narrowing them now to land under 95% would be fitting to the test.

## Two short looks, no vote

**What causes the errors? No single thing.** A second, plainer matcher was run on the same photos of the 15 old hills. Of the errors of 1 to 5 m, it made the same one 37% of the time (average over hills), against about 10% by chance. In Santa Cruz it was 91%, which points to the photos or the ground there. In Ventura it was 9%, which points to the matching. Both matchers see the same shadows and leaning trees, so agreement can't separate those from a misplaced photo. (`results/same-mistake.txt`)

**Is there enough still ground around the real slide? Often not, with photos this size.** *(Corrected after review: this first said "mostly", from counting patches alone.)* See the next section. The state map alone would have counted much moving ground as still, so the city's outlines of the moving area plus 150 m are left out too. Those outlines carry no date and may be a year or so old. (`results/slide-ground.txt`)

## Two limits the review found

**1. Still ground on one side isn't enough, and the tool couldn't tell.** On the 12 new hills, with still ground only to the north, 34% of answers were right and nothing was refused. The tilt is fitted on one strip and then stretched across the square, which put the middle hill off by 0.9 m. The strip itself still looked fine. (`results/which-sides.txt`)

**Fixed after the test, with no effect on any score above.** The tool now works out how far an error on the still ground can grow by the time it reaches the square. It's about 2 with ground on three sides and about 11 with one. Layouts up to 4.7 held and those at 5.7 or more failed, so it refuses above 4.2. That limit was chosen on hills already used, so it hasn't been tested on fresh ones. Every scored hill is at 2.5 or below.

On the real slide, of 30 squares: 5 have too little still ground, 16 more have it nearly all on one side, and **9 can be judged**. Those counts use photos 3 km across. Photos that cover the whole slide and more ground around it should help, which is a question for the next plan.

**2. If all the ground around moves together, the tool can't see it.** It measures movement against the ground around, so the answer shifts by the same amount and the bars stay narrow. When only one side moves as a block, most of that ends up in the tilt, with the same result. Scattered moving patches do widen the bars. So the still ground has to come from a good map. The tool can't check it.
