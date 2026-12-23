# 10. A 90% error bar that was right 77% of the time

**The idea.** Take areas where the true answer is known. Widen the bars until 90% of the answers fall inside. If new places are like those places, the promise carries over. This is called conformal calibration.

**The catch is "like those places".** We set the bars on 86,137 matches and got 77% on new hills. How?

**Matches aren't the sample. Photos are.** A photo gets flattened onto the map by a computer that knows the camera's position and the shape of the ground, both a little wrong. So a whole hillside can sit half a meter too far east. Every patch on it is wrong together. The two areas used to set the bars happened to have very well placed photos. That's two lucky draws, not 86,137.

**Why didn't "do the neighbors agree?" catch it?** They did agree. They were all wrong by the same amount.

**The repair** used 13 areas, each counting the same. When we left out one at a time, it averaged 90%. On two new areas it got 74%. An average over places is not a promise for the next place.

**Remember**
- Count the things that vary independently. Here that's photos and hills, not patches.
- Agreement is not accuracy.
- A bar can only cover the kinds of error it was shown.

**Try it.** Run `python -m eval.set_bars "Laguna Beach hills"`, then the same with `"Malibu hills"`. How different are the scales, and what does that say about using one area?
