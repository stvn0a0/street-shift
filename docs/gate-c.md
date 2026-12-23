# Gate C: the real slide

**What is tested: north-south movement only.** The design first asked for both directions at once. Planning showed that the tool would answer only 22% of the slide that way, about 4 of 18 sealed markers, which can't be judged. North-south covers about 75%. This smaller claim was chosen on 2026-12-23, before any sealed marker was opened. The 18 opened markers had already shown that north-south was the better direction, so only the sealed ones can confirm it.

**Method:** the frozen bars from version 2 (`results/bars-v2.json`), unchanged. One wide photo pair, 5.6 by 4.8 km. The tilt between photos and the width of the bars come from still ground up to 1.5 km around the slide: on land, over 150 m from the city's outlines of the moving area, and over 50 m from older landslides on the state map. Each direction is refused by itself, when its bar is over 1.5 m each way.

## Step 1: three fresh hills, lines fixed before downloading them (2026-12-23)

Burbank foothills, Escondido hills and Danville hills, never used before. The slide's outline, its sea and its still ground are laid over each hill. Movement up to about 7 m, with stretching, is added inside the outline, in 8 versions. North-south answers must be:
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

The first plan would have ended as "too few to judge", as expected. (`python -m eval.gate_c opened`, output in `results/gate-c-opened.txt`)

## Step 3: the lines for the sealed markers, fixed before opening them

Counting only markers that the survey says moved over 1 m in total, once, from the commit tagged `gate-c-frozen`:
1. At least half of them, and no fewer than 10, get a north-south answer. Otherwise the result is "too few to judge", not a pass.
2. At least 80% of those answers are right.
3. The middle north-south error is 1.0 m or less.

**A pass is "held up in a small test", never "proven".** With 10 to 16 answers, bars that are really right only 70% of the time would still pass about 16 to 38% of the time, and neighboring markers move together. The research before this project had read the whole survey, so the markers were not secret from the start. Between the sealing and this test, only the opened half was used.
