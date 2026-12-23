# Early look: the network ties with the best simple rule

2026-12-22. Trained on Topanga, Hollywood Hills and Whittier hills. Checked on Laguna Beach hills, which also picked the network's checkpoint, so the numbers slightly favor the network. The test areas have not been downloaded.

**Verdict: no better than the best rule, so work stopped here as planned.**

90th-percentile miss among the 60% of matches each method trusts most:

| Method | Miss |
|---|---|
| Fixed bar | 1.72 m |
| Backward match | 1.33 m |
| Peak ratio | 1.07 m |
| Logistic regression | 0.88 m |
| Neighbors | 0.86 m |
| Network, 3 runs | 0.85, 0.86, 0.87 m |
| Knowing every error (the limit) | 0.59 m |

Run 0 against neighbors: 1.4% better, 95% interval -3.3% to 5.7%.

## Why
- Beating the best rule by 20% here means reaching about 0.69 m, and the limit is 0.59 m.
- Much of the error left in trusted matches is shared by the whole neighborhood: the photo itself is slightly stretched there. One patch can't show that.

## What seems to be missing
A quick side test with boosted trees on the same area (`miss, keep 60%`):

| Signs used | Miss | Against neighbors |
|---|---|---|
| the same three signs | 0.87 m | -1% |
| plus ground steepness | 0.84 m | 2% |
| plus how the wider area moved (up to about 230 m away) | 0.67 m | 23%, interval 19 to 26% |

This was found on the tuning area after looking, so it is a lead, not a result.

## The catch
On still hills, a patch that moves differently from its wider area is a photo error. On a landslide it can be real movement. A model given the wider area must also be trained on ground where blocks really move apart, or it will distrust exactly what we want to measure.
