# 4. Making right answers, and three warning signs

**The idea.** Real photos of still hills, taken two years apart, contain every real problem: plants, shadows, leaning trees. The ground didn't move, so we add a move ourselves. Then we know the right answer, and measured minus added is the error.

**Don't leave fingerprints.** Moving a photo by part of a pixel blurs it slightly. If only one photo were blurred, a network could learn to spot that. So both photos always get resampled, and either one can get the big move.

**Three warning signs, no training needed**
1. **Peak ratio:** is the best position clearly better than the second best?
2. **Backward match:** match from photo two back to photo one. Do you return to the start?
3. **Neighbors:** did the patches around it move the same way?

**The best example of trouble so far.** Whittier hills, 2022 to 2024: the median error is 3.7 m. The roads line up perfectly, but the sun was on the other side, so every hill shadow flipped.

**Remember**
- error = measured - true
- Shadows are edges too, and they move without the ground moving.

**Try it.** In `dataset.py`, make neighbors use the mean instead of the median. Why does one bad neighbor now matter more?
