# Gate D: the 2019 Ridgecrest earthquake

**What this is:** a comparison, not a test against the truth, and it never had a pass line. The tool measures how far the ground jumped across the fault, and the answers are set beside a movement map published by the US Geological Survey (USGS). That map also comes from matching photos, sharper ones taken by satellites. Agreement means that two methods agree.

**What is new here:** the matcher, the warning signs and the error-bar rule are the frozen ones from version 2 (`results/bars-v2.json`). The jump is new. After an earthquake nothing nearby stayed still, so there is no still ground to measure against. Instead, a patch 200 m west of the rupture is compared with a patch 200 m east of it.

![Our jumps beside the USGS map's, along the fault](gate-d.svg)

## Step 1: checking the bars on the photos alone

Two patches on the same side of the fault, 400 m apart and at least 600 m from every mapped rupture, should show no jump. What they do show is mostly the tool's own error. The lines were fixed before any measurement: `FEWEST` and `WIDEST` in `streetshift/quake.py`, `GO_ON` in `eval/gate_d.py`. Command: `python -m eval.gate_d check`

| Line | Needed | Got |
|---|---|---|
| Same-side pairs with an answer | 100 | 157 east-west, 176 north-south |
| Pairs inside the bar | 90%, at a width of 6 or less | 97.5% and 98.9%, at the usual width of 3.2 |
| Places along the fault with an answer in at least one direction | 40% | 87% (47 of 54) |

Our middle jump also had to point west and north, because this rupture is known to have slipped that way. It did: 1.36 m west and 3.13 m north.

## Step 2: one comparison

The answers were saved in the commit tagged `gate-d-answers`, before the map was downloaded. The comparison ran once, from the commit tagged `gate-d-frozen`. (`results/gate-d-score.txt`)

| | North-south | East-west |
|---|---|---|
| Places along the fault | 54 | 54 |
| Answered | 45 | 41 |
| Of those, the map has too little data | 7 | 5 |
| **Inside our bar** | **38 of 38** | **36 of 36** |
| Middle error | 0.11 m | 0.38 m |
| Middle bar, each way | 1.06 m | 1.14 m |
| Guess "nothing moved": inside the bar | 1 of 38 | 13 of 36 |
| Guess "nothing moved": middle error | 3.18 m | 1.44 m |

At 19 of the 54 places a second mapped crack runs between the patches, or a crack runs through one of them. The comparable answers there are inside their bars too: 17 of 17 and 15 of 15.

**On foot:** 115 slips measured by geologists in this area have a middle of 2.25 m, against about 3.5 m along the fault for both photo methods. That isn't a miss. They measured right at the main crack, and the photos catch everything that moved within 200 m of it on each side.

## What can be said

- In a place it had never seen, with a new way of measuring, the tool agreed with the USGS map within its bars at every place that could be compared.
- **The bars are too wide here.** They promise 90% and caught 100%. In the north-south direction the middle bar is about ten times the middle error.
- **East-west is weaker.** For 13 of 36 places, "nothing moved" was inside the bar too, so the answer there says little. East-west was also the harder direction on the landslide.
- **The hardest stretch isn't covered.** Between about 3.4 and 4 km the tool says "cannot tell", and the USGS map has too little data there as well.
- The 74 answers aren't 74 separate proofs. They come from one pair of photos of one earthquake, and neighbors move together.
- It says nothing about movement over 9.6 m, or about ground with more plants or buildings.

## What was decided along the way

- **A review before the download** found that a map laid out differently than expected could have crashed the single run, or been scored wrongly without a word. Its header is now checked first, and the scoring was rehearsed on made-up maps.
- **The map files name no map system.** The check stopped on that before any movement value was read. The publisher's page says UTM zone 11N, so that's used. It doesn't name the exact version, a difference of 1 to 2 m, against squares 77 m wide. After this fix the tag `gate-d-frozen` was moved. The saved answers are the same in both tagged commits.
- **Signs and units aren't stated either.** The rule was fixed before the download: the west side went north and west, and units are whichever of meters or centimeters is closer to the slips measured on foot. It chose meters. So this comparison couldn't have caught a sign error in the map. A sign error in ours would have shown.
- 54 places, not 55: one falls in a 25 m gap between two mapped lines.
- The two pairs of photos cover different times: August 2018 to May and June 2020 for ours, July 2018 to July 2019 for theirs. Ours includes any slow movement in the year after.

## Inputs

These files aren't in the repo. First 16 digits of their SHA-256:

| File | SHA-256 |
|---|---|
| `data/photos/ridgecrest_2018.npy` | `793163b1629d16b7` |
| `data/photos/ridgecrest_2020.npy` | `95bfa2f1fecf5180` |
| `data/quake/usgs_EW.tif` | `e7a527c7c5598b8e` |
| `data/quake/usgs_NS.tif` | `6bdf4de5c7428b6a` |
| `data/quake/rupturetrace_v4.kml` | `1d189814e681cb3d` |
| `data/quake/M7.1_surface_displacement_v5.txt` | `ff52fc885a1e94cc` |

Sources: USDA NAIP photos of 2018 and 2020; [USGS movement map](https://doi.org/10.5066/P9QRZ6NR) (Barnhart, Gold and Hollingsworth), the pair of July 7, 2018 and July 14, 2019; [USGS rupture trace and field slips](https://doi.org/10.5066/P986ILE2) (DuRoss, Gold, Scharer and Dawson).
