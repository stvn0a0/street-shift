# Gate B: are the error bars right on hills?

**Verdict: MISS. 76.9% of the answers were inside their bars (95% interval 73.3 to 80.1%), with 59.1% of patches answered. The line was 85%.** Run once, on 2026-12-23.

**The one repair: MISS as well. 74.3% inside (68.5 to 79.4%), with 58.4% answered.** The bars don't keep their 90% promise on hills they haven't seen.

## Fixed before scoring (2026-12-23)

**Rule: comparing with neighbors. Scale: 1.09.** Set on Santa Barbara foothills and San Luis Obispo, which nothing had learned from: 86,137 matches, each area in 8 versions, half stretched and half sliding.

| Rule | Scale | Patches it can answer at 90% | Middle bar, east-west and north-south |
|---|---|---|---|
| Neighbors (chosen) | 1.09 | 74.2% | 0.70 m, 0.39 m |
| Logistic | 1.16 | 72.8% | 0.59 m, 0.38 m |
| Peak ratio | 1.04 | 70.1% | 0.68 m, 0.40 m |
| Fixed, backward | none | can't keep the promise | |

Logistic was to stay unless neighbors could answer over one percentage point more. It answers 1.4 points more, so this was close.

- **Refuses** when either bar is over 1.5 m each way, when the shift is over 16 pixels (9.6 m), or when the patch is blank.
- **Pass:** 85 to 95% of the answers inside both bars, on Malibu hills, La Canada foothills, San Clemente and Pacifica together, and no area under 80%. Same mix of ground.
- **If it misses:** one repair, written down first, scored on Thousand Oaks hills and Santa Cruz foothills.
- **Not fully fresh:** the errors on these four areas were seen at gate A. Their bars never were.
- Command, run once: `python -m eval.gate_b`

## Result

Neighbors, scale 1.09, answered 59.1% of patches.

| Area | Inside | Answered |
|---|---|---|
| Malibu hills | **51.0%** | 53.5% |
| La Canada foothills | **77.3%** | 53.0% |
| San Clemente | 89.0% | 59.9% |
| Pacifica | 85.5% | 69.4% |

With their own scales, logistic had 79.1% inside (54.4% answered) and peak ratio 76.3% (49.3%), so another rule wouldn't have passed either. Stretching isn't the cause: plain ground had 79.2% inside.

## Why it missed

*Corrected after an independent review. This section first said that the photos are misplaced over about a kilometer. The distance was wrong and the cause isn't proven.*

**Each place has its own error, mostly east-west, and the places around it share part of it.** The same place misses by nearly the same amount in all eight made-up versions. So matches look good, neighbors agree, and the answer is still off.

Taking away the error shared with the surroundings shows how far it reaches. Share inside the same bars:

| Area | As scored | Shared within 1 km removed | Within 580 m | Within 270 m |
|---|---|---|---|---|
| Malibu hills | 51.0% | 65.3% | 72.4% | 82.7% |
| La Canada foothills | 77.3% | 89.0% | 91.6% | 94.5% |
| San Clemente | 89.0% | 90.0% | 92.0% | 94.2% |
| Pacifica | 85.5% | 86.5% | 89.6% | 92.9% |

So it's mostly shared over a few hundred meters. In Malibu, the east-west errors of two places 77 m apart go together (0.53, where 1 is the same), but not at 614 m (0.02). Only La Canada has much that reaches a kilometer.

**What causes it is not known.** The photos may be placed slightly wrong, the match may follow shadows or leaning trees and roofs on a slope, or the ground may have moved. These photos alone can't say which. The review ruled out the plane fit, the made-up shifts, a mistake in looking up the bars, and seams between photo files.

**Why the bars didn't cover it:** the two calibration areas have small place errors (0.53 and 0.26 m east-west, against 1.26 m in Malibu). Their 86,137 matches are really only two samples of how bad a hill can be. (`python -m eval.why_gate_b`, output in `docs/results/gate-b-why.txt`)

## The one repair, written before scoring it

- **Change:** set the bars on all 13 used areas instead of two, each counting the same however many answers it gives. Nothing else about the method changes. The rule is picked again in the same way: logistic answers 44.7%, neighbors 40.4%, so **logistic, scale 1.44**.
- **Checked by leaving out one area at a time:** 89.8% inside on average with 45% answered, and only Malibu under 80% (68%). Whittier got answers for just 6% of patches. Adding a fixed amount for the shared error came out level. Scaling east-west by itself was tried too, but not in a fair way, so it shows nothing.
- **Cost:** far fewer answers.
- **Weak spots:** six of the 13 areas also trained the rule. The spare areas' errors were seen at gate A, where a third of Santa Cruz was 2 to 10 m off, so a miss there is quite possible. The repair wasn't changed because of that.
- **Scored once** on Thousand Oaks hills and Santa Cruz foothills, same line: 85 to 95% inside together, neither under 80%.

## The repair's result

Logistic, scale 1.44, answered 58.4% of patches.

| Area | Inside | Answered | Answers over 3 m off |
|---|---|---|---|
| Thousand Oaks hills | 77.8% | 38.0% | 0.0% |
| Santa Cruz foothills | 72.6% | 78.2% | **6.8%** |

With its own repaired scale, the neighbors rule had 86.0% inside (46.4% answered), but its worse area was at 79.0%, so it would have missed the 80% line for single areas. It had no vote.

## What this means

- **The tool can tell when a match is poor. It can't tell when a good match gives the wrong answer.** A patch can line up, agree with its neighbors, and still be half a meter off, or several meters in part of Santa Cruz.
- **Two photos aren't enough to catch that.** Catching it takes outside information: ground known to be still within a few hundred meters, a third photo, or survey points.
- **"90%" can't be printed next to an answer from this version.** What was measured on new hills is 74 to 77%, while answering 58 to 59% of patches.
- No untouched hill areas are left, so any further change to the bars can't be tested fairly on these 15 areas.
