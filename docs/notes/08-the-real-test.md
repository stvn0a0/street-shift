# 8. The real test said no, twice

**What happened.** On hills nobody had looked at, the boosted trees were 9% better than the best simple rule. The network was then given the one retry and was 17% better. The line was 20%, so both missed.

**Why not move the line to 15%?** Because we'd be choosing it after seeing the answer. A line you can move always passes. "It was 17%, and I had asked for 20%" is a stronger sentence than "it passed".

**Why did the trees fool us?** They tied with the network on Laguna Beach, one area. One area is one sample of what hills can be like, however many thousand matches it holds. The matches inside it share the same sun, plants and photo errors.

**Why does the interval matter?** 17.2% is one number from two areas. Redrawing 500 m blocks of ground gives 10.9 to 24.6%. The gain is very likely real. Whether it's above 20% is not something this test can settle.

**An error you can't see.** One match had both photos lined up neatly and was still 8 m off, because the photos disagree about where that hillside is. No judge that sees only the patch can catch that.

**Why did the network win at all?** The easy story was "it looks at the photos". A reviewer painted the photos gray and the score didn't change. The network was using the detailed map of how the neighbors moved. **To learn what a model uses, take it away and score again.**

**Remember**
- Thousands of matches from one place are not thousands of independent tests.
- Set the line first, score once, report the miss.
- A good match between photos is not proof that the photos are in the right place.

**Try it.** In `eval/gate_a.py`, change `KEEP` to 0.4 and run the dry run on Laguna Beach. Why does the gain change, and why would it be wrong to pick `KEEP` this way?
