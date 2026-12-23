# 12. What 13 markers can and can't prove

**What we did.** Surveyors measured markers on the slide with GPS. Half were kept sealed until everything was frozen. Then we opened them once. The tool answered 13 of the 15 that had moved over a meter, and all 13 were inside their bars.

**Is it right 100% of the time?** No. Suppose the tool were right only 80% of the time. It would still get 13 out of 13 about once in 18 tries (0.8 multiplied by itself 13 times is 0.055). So 13 for 13 rules out a bad tool, but not an 80% one.

**It's really fewer than 13.** The markers sit in 7 small areas, and ground in one area moves together. If the tool is right about one marker, it's probably right about its neighbor. Counting areas, it's more like 7 for 7, and a tool that is right 65% of the time could do that about once in 20 tries.

**What makes it worth something anyway**
- The lines were written before the seal was opened.
- Simple guesses did much worse. "Nothing moved" got 0 of 13. "Everything moved 4.1 m south" got 8 of 13.
- The markers come from surveyors on the ground, not from photos.

**The near miss.** The final script would have locked itself out before reading one marker, with its only chance used up. All the tests were green, because they swapped that part for a stand-in. A reviewer found it by running the whole thing on a made-up slide.

**Remember**
- A perfect score on a small test is still a small test.
- Count independent things, not rows.
- For something you can run only once, rehearse the whole run on made-up data.
- Say what you tested. Here it's north-south movement only, on one slide, between two dates.

**Try it.** In Python, work out `0.9 ** 13` and `0.7 ** 13`. Then find how many markers in a row you'd need before an 80% tool would manage it only once in 100 tries.
