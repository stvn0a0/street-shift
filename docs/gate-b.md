# Gate B: are the error bars right on hills?

**Verdict: MISS. 76.9% of the answers were inside their bars (95% interval 73.3 to 80.1%). The line was 85%.** Run once, on 2026-12-23.

**The one repair: MISS as well. 74.3% inside (68.5 to 79.4%).** The bars don't keep their 90% promise on hills they haven't seen.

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

With their own scales, logistic had 79.1% inside and peak ratio 76.3%, so another rule wouldn't have passed either. Stretching isn't the cause: plain ground had 79.2% inside.

## Why it missed

**The photos themselves are slightly misplaced, over stretches of about a kilometer, mostly east-west.** Every patch nearby is off by the same amount, so matches look good and neighbors agree on the same wrong answer. The spread of this shared error, east-west:

| | Shared error |
|---|---|
| Calibration: Santa Barbara, San Luis Obispo | 0.17, 0.15 m |
| San Clemente, Pacifica | 0.17, 0.33 m |
| La Canada, Malibu | 0.47, 0.64 m |

The two calibration areas happened to be among the calmest of the 13. Their 86,137 matches are really only two samples of how well a photo can be placed. (`docs/results/gate-b-why.txt`)

## The one repair, written before scoring it

- **Change:** set the bars on all 13 used areas instead of two, each counting the same however many answers it gives. Nothing else about the method changes. The rule is picked again in the same way: logistic answers 44.7%, neighbors 40.4%, so **logistic, scale 1.44**.
- **Checked by leaving out one area at a time:** about 90% inside on average, with only Malibu under 80% (69%). Two fancier repairs did no better: scaling east-west by itself, and adding a fixed amount for misplaced photos.
- **Cost:** far fewer answers.
- **Weak spots:** six of the 13 areas also trained the rule. The spare areas' errors were seen at gate A, where a third of Santa Cruz was 2 to 10 m off, so a miss there is quite possible. The repair wasn't changed because of that.
- **Scored once** on Thousand Oaks hills and Santa Cruz foothills, same line: 85 to 95% inside together, neither under 80%.

## The repair's result

Logistic, scale 1.44, answered 58.4% of patches.

| Area | Inside | Answered | Answers over 3 m off |
|---|---|---|---|
| Thousand Oaks hills | 77.8% | 38.0% | 0.0% |
| Santa Cruz foothills | 72.6% | 78.2% | **6.8%** |

With its own repaired scale, the neighbors rule had 86.0% inside, but Thousand Oaks or Santa Cruz was at 79.0%, so it would have missed the 80% line for single areas. It had no vote.

## What this means

- **The tool can tell when a match is poor. It can't tell when a photo is in the wrong place.** Both photos can look perfect and agree with every neighbor, and still sit half a meter, or in part of Santa Cruz several meters, from where they should be.
- **Two photos aren't enough to catch that.** Catching it takes outside information: ground known to be still close by, a third photo, or survey points.
- **"90%" can't be printed next to an answer from this version.** What was measured on new hills is 74 to 77%.
- No untouched hill areas are left, so any further change to the bars can't be tested fairly on these 15 areas.
