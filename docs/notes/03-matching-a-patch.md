# 3. How a patch is matched

**The idea.** Cut a 77 m square from the first photo. Slide it over the second and score every position. The best score is where the ground went.

**Edges, not brightness.** Grass is brown one year and green the next, but a road's edge stays an edge. So we compare edges, and tone down very strong ones so a single white roof can't outvote everything else.

**The Fourier trick.** Scoring every position one by one is slow. A Fourier transform turns an image into waves. Sliding an image only changes the timing of its waves, so one multiplication scores all positions at once.

**Between pixels.** The best whole pixel isn't good enough, because 1 pixel is 60 cm. The first version fitted a parabola through three whole-pixel scores. A test showed it was off by up to 0.07 pixel, in a pattern that repeated with the shift. Now the score is read every 0.1 pixel around the peak, and the parabola is fitted there.

**Remember**
- Shift in space = timing change in waves.
- A test with a strict limit found a bias nobody would have seen on a map.

**Try it.** Set `FINE` in `match.py` to 2 and run `pytest tests/test_match.py`. How big does the error get?
