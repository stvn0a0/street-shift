# Gate B: are the error bars right on hills?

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
