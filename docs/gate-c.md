# Gate C: the real slide

**What is tested: north-south movement only.** The design first asked for both directions at once. Planning showed that the tool would answer only 22% of the slide that way, about 4 of 18 sealed markers, which can't be judged. North-south covers about 75%. This smaller claim was chosen on 2026-12-23, before any sealed marker was opened. The 18 opened markers had already shown that north-south was the better direction, so only the sealed ones can confirm it.

**Method:** the frozen bars from version 2 (`results/bars-v2.json`), unchanged. One wide photo pair, 5.6 by 4.8 km. The tilt between photos and the width of the bars come from still ground up to 1.5 km around the slide: on land, over 150 m from the city's outlines of the moving area, and over 50 m from older landslides on the state map. Each direction is refused by itself, when its bar is over 1.5 m each way.

## Step 1: three fresh hills, lines fixed before downloading them (2026-12-23)

Burbank foothills, Escondido hills and Danville hills, never used before. The slide's outline, its sea and its still ground are laid over each hill. Movement of up to 9.6 m each way, with stretching, is added inside the outline, in 8 versions. North-south answers must be:
- at least 85% right on average, and at least 80% on each hill
- given for at least 40% of patches on average

There is no top limit, because these bars are known to be wide for one direction. Command, run once: `python -m eval.slide_check`

**Result: PASS.** 99.1% right on average (98.7, 99.5 and 99.1%), with 90.8% of patches answered. The middle bar was 0.67 to 0.78 m each way, against a middle error of 0.13 to 0.19 m, so these bars are several times wider than they need to be on hills like these. (`results/slide-check.txt`)

## Step 2: rehearsal on the 18 opened markers

These were already seen in the first offset check, so this proves nothing new. It was allowed to stop the test, and it didn't: it would have stopped if fewer than half of the markers that moved over 1 m got an answer, or under 80% of the answers were right.

| 16 opened markers that moved over 1 m | Answered | Right | Middle error |
|---|---|---|---|
| **North-south** | 13 | 92% | 0.25 m |
| Both directions, the first plan | 4 | 75% | 0.78 m |
| East-west, bars up to 3 m, rough | 10 | 90% | 0.61 m |
| Guess: the slide's middle movement, 1.7 m south everywhere | 13 | 15% | 1.83 m |
| Guess: nothing moved | 13 | 8% | 3.57 m |

The first plan would have ended as "too few to judge", as expected. A fairer guess, the middle movement of the places the photos see moving (4.1 m south), gets 7 of 13 right with a middle error of 0.97 m. (`python -m eval.gate_c opened`, output in `results/gate-c-opened.txt`)

**Is the still ground still?** Its leftover movement is under 0.1 m each way to the north, east and west. To the south there are only 150 clear places along the shore, at 0.25 m west and 0.18 m north.

**A review before opening the seal** reproduced these numbers and found that the sealed run would have locked itself out before reading any marker. That's fixed, and a full run on a made-up slide and survey now tests it. The answers are saved before anything is scored. If a run breaks off before that, it may be finished on the same commit. No line, bar or answer changed. All eight photo tiles were flown on May 11, 2022 and May 6, 2024, the days used here.

## Step 3: the lines for the sealed markers, fixed before opening them

Counting only markers that the survey says moved over 1 m in total, once, from the commit tagged `gate-c-frozen`:
1. At least half of them, and no fewer than 10, get a north-south answer. Otherwise the result is "too few to judge", not a pass.
2. At least 80% of those answers are right.
3. The middle north-south error is 1.0 m or less.

**A pass is "held up in a small test", never "proven".** With 10 to 16 answers, bars that are really right only 70% of the time would still pass about 16 to 38% of the time, and neighboring markers move together. The tool refuses anything over 9.6 m, and the opened markers moved 5.9 m at most, so this says nothing about faster ground. The research before this project had read the whole survey, so the markers were not secret from the start. Between the sealing and this test, only the opened half was used.

## Inputs

The photos, outlines and survey aren't in the repo. First 16 digits of their SHA-256:

| File | SHA-256 |
|---|---|
| `data/slide/g2022.npy` | `1837bbbcb02dbf5e` |
| `data/slide/g2024.npy` | `1fb70b0e208d5409` |
| `data/slide/dem.npy` | `3f518920bad5ca31` |
| `data/slide/cgs10.geojson` | `248d4eb6abdac06b` |
| `data/outline/rpv0.geojson` | `a1f3cfa5f558a150` |
| `data/outline/rpv1.geojson` | `074d81dd34758daf` |
| `data/outline/rpv2.geojson` | `e3652e07856e9121` |
| `data/survey/pos.json` | `6542170bd1ba961c` |
| `docs/results/bars-v2.json` | `7724bde3f9dd3243` |

The slide photos are the four NAIP tiles 3311813_se, 3311814_sw, 3311821_ne and 3311822_nw of each date, in gray, resampled by a third of a pixel onto one 0.6 m grid with its corner at 371000 E, 3738200 N (UTM 11 north).
