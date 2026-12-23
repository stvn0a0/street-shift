# 9. The matcher in C++

**The question.** A patch is 128 x 128 pixels. Where did it go? Try every shift, and score how well the edges line up.

**Why Fourier transforms.** Trying 41 x 41 shifts one by one means 1,681 full comparisons. A Fourier transform turns a picture into a sum of waves. If the ground moves, every wave keeps its size and only turns by an angle. Multiply one photo's waves by the other's, turned backward, and transform back: out comes the score of *every* shift at once.

**How the fast transform works** (`core/fft.hpp`). Split the signal into even and odd positions, transform each half, and combine them. Do that 7 times, because 2^7 = 128. That's 7 rounds of 64 small steps instead of 128 x 128 = 16,384.

**Below one pixel** (`refine` in `core/match.cpp`). The waves are smooth, so they can be read *between* pixels. We read the score every 0.1 pixel around the peak, then fit a small parabola through the top three.

**Why C++ when the graphics card is 16 times faster?** A visitor's phone has no Python. The same C++ becomes a 20 KB file that runs in the browser.

**How do we know it's right?** 11,552 real patches through both versions. The largest difference is 0.0012 pixel.

**Remember**
- Moving a picture only turns its waves. That's the whole trick.
- Two versions that agree can still share a mistake. The known-shift tests check the answer itself.

**Try it.** In `core/match.cpp`, change the exponent `0.6f` to `0.5f` and run `pytest tests/test_fast.py`. The known-shift test still passes. Which one breaks, and why is it worth having both kinds of test?
