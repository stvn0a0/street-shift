# Gate C: the real slide

**What is tested: north-south movement only.** The design first asked for both directions at once. Planning showed that the tool would answer only 22% of the slide that way, about 4 of 18 sealed markers, which can't be judged. North-south covers about 75%. This smaller claim was chosen on 2026-12-23, before any sealed marker was opened. The 18 opened markers had already shown that north-south was the better direction, so only the sealed ones can confirm it.

**Method:** the frozen bars from version 2 (`results/bars-v2.json`), unchanged. One wide photo pair, 5.6 by 4.8 km. The tilt between photos and the width of the bars come from still ground up to 1.5 km around the slide: on land, over 150 m from the city's outlines of the moving area, and over 50 m from older landslides on the state map. Each direction is refused by itself, when its bar is over 1.5 m each way.

## Step 1: three fresh hills, lines fixed before downloading them (2026-12-23)

Burbank foothills, Escondido hills and Danville hills, never used before. The slide's outline, its sea and its still ground are laid over each hill. Movement up to about 7 m, with stretching, is added inside the outline, in 8 versions. North-south answers must be:
- at least 85% right on average, and at least 80% on each hill
- given for at least 40% of patches on average

There is no top limit, because these bars are known to be wide for one direction. Command, run once: `python -m eval.slide_check`

**Result: PASS.** 99.1% right on average (98.7, 99.5 and 99.1%), with 90.8% of patches answered. The middle bar was 0.67 to 0.78 m each way, against a middle error of 0.13 to 0.19 m, so these bars are several times wider than they need to be on hills like these. (`results/slide-check.txt`)
