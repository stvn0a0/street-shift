# Gate A: the real test

**Verdict: MISS. The boosted trees beat the best simple rule by 9.4% (95% interval 4.6 to 13.7%). They needed 20%.** Run once, on 2026-12-22.

Frozen before any test photo was downloaded:
- Decides: the boosted trees, trained on the six training areas. Fingerprint of their answers on Laguna Beach: 47b22386c1028684.
- Reported beside them, without a vote: three network runs. SHA-256 of their weights:
  - *seed0.pt: c9429dc14b112d95d95fe8ddd3a92bbc2a552bb7fd274f3f45ac93a6a01345b5
  - *seed1.pt: 9c09c7e00ea46a889e198ad0d6251c398c98561823901fb7f4621474c6db638f
  - *seed2.pt: 5248cb5ad0211997832818e9d8a8aa36b14ad03e1e6bb6128c55d10fb5c70443
- Command, run once: `python -m eval.run_gate_a "Malibu hills" "La Canada foothills" "San Clemente" "Pacifica"`
- Pass: trees at least 20% better than the best simple rule on all four areas together, with the 95% interval above zero.

## Result

90th-percentile miss among the 60% of matches each method trusts most. 44,732 matches on four areas nobody had looked at.

| Method | Error | Better than the best simple rule |
|---|---|---|
| Fixed (no information) | 2.52 m | |
| Backward match | 1.95 m | |
| Peak ratio | 1.44 m | |
| Neighbors | 1.23 m | |
| Logistic with the wider view (best simple rule) | 1.06 m | |
| **Boosted trees (decides)** | **0.96 m** | **9.4% (4.6 to 13.7)** |
| Network, 3 runs (no vote) | 0.87, 0.86, 0.87 m | 17.4, 18.8, 17.6% |
| Perfect | 0.64 m | 39% |

| Area, same measure | Best simple rule | Trees | Networks | Perfect |
|---|---|---|---|---|
| Malibu hills | 1.61 m | 1.52 | 1.36, 1.31, 1.36 | 1.14 |
| La Canada foothills | 1.03 m | 0.95 | 0.91, 0.93, 0.94 | 0.72 |
| San Clemente | 0.67 m | 0.58 | 0.58, 0.58, 0.59 | 0.52 |
| Pacifica | 0.74 m | 0.49 | 0.50, 0.47, 0.49 | 0.39 |
| All, stretched and turned | 1.33 m | 1.28 | 1.09, 1.15, 1.15 | 0.68 |
| All, made-up sliding ground | 1.03 m | 0.96 | 0.85, 0.85, 0.86 | 0.63 |

Matching error with no refusing (median, 90%):

| Matcher | One shift | Stretched | Sliding |
|---|---|---|---|
| Ours | 0.58, 2.49 m | 0.61, 2.73 m | 0.57, 2.50 m |
| Plain correlation | 1.24, 13.74 m | 1.41, 14.57 m | 1.21, 13.09 m |
| RAFT, pretrained, not retrained | 0.97, 3.58 m | 1.27, 4.73 m | 0.97, 3.56 m |

![Kept, refused, wrong](gate-a-examples.png)

Left 2022, right 2024, moved back by the measured shift. Picked by a fixed rule, not by hand. Top: a typical kept match, 0.19 m off. Middle: refused, 20.8 m off. Bottom: the worst mistake among the kept, 6.1 m off, on tree cover.

## What it means

- **One practice area misled the choice.** On Laguna Beach the trees and the network tied, so the simpler trees were put forward. On new hills the trees lost ground and the network didn't.
- **RAFT misled in the same way.** It beat our matcher on Laguna Beach and lost clearly on the four test areas.
- **Hindsight, not a verdict** (worked out after the result): each network run is 9 to 10% better than the trees on these areas, and 10 to 12% on sliding ground, with every interval above zero. Seeing the photos seems to help on unfamiliar hills. Averaging the three runs gives 18.7%, no better than one run.
- Every method does worst in Malibu, where even perfect knowledge leaves 1.14 m.

## The one retry: rules written before training

I chose on 2026-12-22 to retry with the network.

- **What changes, and why:** the network becomes the model being judged, because the photos seem to help on unfamiliar hills. It trains on ten areas instead of six, by adding the four used test areas, because one more kind of hill is what it lacked. Network, settings, 8 passes, and random seeds 0, 1 and 2 stay the same.
- **Which run is judged:** the one with the lowest loss on Laguna Beach. The other two are reported without a vote. Trees and all five simple rules are refitted on the same ten areas.
- **Pass:** the same as before. At least 20% better than the best simple rule on both spare areas together (Thousand Oaks hills and Santa Cruz foothills), with the 95% interval above zero.
- **Scored once.** The spare areas are downloaded only after the trained networks are frozen. If this misses, the best simple rule becomes the product, as the plan says.

Frozen before the spare areas were downloaded. Judged: network 2 (loss on Laguna Beach -1.0221, -1.0254, -1.0270 for runs 0, 1, 2). SHA-256 of the weights:
- *seed0.pt: fe3f18742bad0791192bacdde57163c0f5cb2594d8157b7063ff29cee19e90e3
- *seed1.pt: 89b04ba834c297367ae8c756ebb8225193b7a07cb6eec8e88f6def8969edc7de
- *seed2.pt: e44cf1ccf71e621d50ddaaba2849fc890e9e3f031a3257e7619bed05b3e74083

Run 1 was trained twice: the first attempt was cut off by a time limit in its last pass and thrown away.
