# 10. A 90% error bar that was right 77% of the time

**The idea.** Take areas where the true answer is known. Widen the bars until 90% of the answers fall inside. If new places are like those places, the promise carries over. This is called conformal calibration.

**The catch is "like those places".** We set the bars on 86,137 matches and got 77% on new hills. How?

**Matches aren't the sample. Hills are.** Every place has its own error, and places within a few hundred meters share part of it. We don't know why. The photo may be laid on the map a little wrong, the match may follow shadows on a slope, or the ground may have moved. Either way, nearby patches are wrong together. The two areas used to set the bars happened to have small errors like this. That's two lucky draws, not 86,137.

**Why didn't "do the neighbors agree?" catch it?** They did agree. They were wrong by about the same amount.

**The repair** used 13 areas, each counting the same. When we left out one at a time, it averaged 90%, answering 45% of patches. On two new areas it got 74%, answering 58%. An average over places is not a promise for the next place.

**Remember**
- Count the things that vary independently. Here that's hills, not patches.
- Test your explanation too. We first blamed misplaced photos over a kilometer. A reviewer measured it, and the distance was wrong and the cause unproven.
- Agreement is not accuracy.
- A bar can only cover the kinds of error it was shown.

**Try it.** Run `python -m eval.set_bars "Laguna Beach hills"`, then the same with `"Malibu hills"`. How different are the scales, and what does that say about using one area?
