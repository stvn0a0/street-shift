# 13. The page

**The question:** how do you show a stranger, in a minute, that a measurement is real?

**Let them watch it happen.** The first screen doesn't show a stored picture of a result. Your browser receives two small photos, runs our C++ matcher on them (as WebAssembly, about 2 ms), and slides one photo by the answer. The 2022 photo is red and the 2024 photo is cyan. Red plus cyan is gray, so whatever lines up loses its color. If the road turns gray, the match is right about the road. The trees stay colored, because they really changed.

**What is live and what isn't.** Only the matching is live. The error bar needs the still ground from the whole photo, two files of 75 MB, so Python works it out ahead of time. The page says so. If the browser can't run WebAssembly, the page uses the saved shift and says that too.

**The map is the same grid, four times.** The frozen method measures a patch every 64 pixels. I ran it four times, moving the grid by half a step, which gives a place every 19 m. One of the four runs is exactly the grid that was tested, so the map can't drift away from the tested method. Each place still describes a 77 m square, so neighbors overlap a lot and aren't separate evidence.

**Every number says where it's from.** Each one in the results sections names a file, and a test checks that the file holds that number. It can't tell whether it's the right number from that file, so a person still has to read them.

**What was left out on purpose.** Patches with homes, the places of the survey points, single readings of the hidden markers, and any way to search an address.

## Remember
- A live demo is worth more than a claim, if you say which part is live.
- Red plus cyan is gray: an old trick for comparing two photos by eye.
- Examples are chosen; a test isn't. Say which one you're showing.

## Questions to try
1. Why does the page still need Python, if the matcher runs in the browser?
2. The map has 12,279 places. Why isn't that 12,279 pieces of evidence?
3. A road patch turns gray but the tool refuses it. How can that happen?
