# 2. Putting photos on one grid

**The idea.** To ask "how far did this move?", pixel (100, 200) must mean the same spot on Earth in every photo. The photos come already flattened onto a map grid with 0.6 m pixels, cut into large files. We only paste them together.

**What could go wrong.** If one file's grid were off by a third of a pixel, we'd have to resample it, which blurs it and adds a fake shift. The code refuses instead ("photo grids differ").

**Still ground.** Our right answers assume the hills didn't move. So we drop mapped landslides plus 50 m, and anything 8 m above sea level or lower. The state's landslide map shows none in 8 of the 13 areas we ended up using, which may only mean nobody mapped them.

**Remember**
- Paste, never resample, unless you mean to.
- "Still ground" is an assumption with a known weak spot.

**Try it.** Change `BUFFER_M` in `mask.py` from 50 to 100. Which test breaks, and how much ground is lost?
