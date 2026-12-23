# 7. The network tied. What do you do next?

**What happened.** The first network matched the best simple rule and no better. It would have been easy to try bigger networks until one won. Instead we asked two questions.

**1. How much is there to win?** Rank the matches by their true error, which no real method can do. That's the perfect score: 0.59 m, against 0.86 m for the best rule. If the two had been equal, no network could help.

**2. What kind of error is left?** Mostly the kind a whole neighborhood shares, because the photo itself is slightly stretched there. The network saw one patch at a time, so the answer wasn't in its input. **More layers can't find information that isn't there.**

**The fix.** Show it how the 13 x 13 patches around moved.

**The trap in the fix.** On still hills, "this patch moves differently from its surroundings" always means an error. On a landslide it can be real. Train only on still hills, and the network would learn to distrust landslides. So half of the training photos now contain made-up hillsides that slide on their own.

**Keeping it fair.** The logistic rule gets a summary of the same wider view. The line for going on was written down before the second run.

**Remember**
- Before a bigger model, check the ceiling and the input.
- Ask what's always true in training but false in real use.

**Try it.** In `early.py`, set `slide_share=0` for training. What happens to the score on sliding ground?
