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

# Second early look: the plan, written before running it

I chose the wider view on 2026-12-22.

- **New input:** how the 13 x 13 patches around each one moved (about 230 m each way), compared with the patch itself. The logistic rule gets a six-number summary of the same thing.
- **New training ground:** half of the made-up pairs contain sliding areas: patches of hillside 300 m to 1.6 km across that move up to 12 pixels (7 m) on their own, some with sharp edges and some gradual.
- **Room to win:** holding out one area at a time, the perfect score is only 23 to 38% below the logistic rule with the wider view. So 20% is possible but hard. The gate A line stays at 20%.
- **Boosted trees** on the same signs are reported next to the network. They're a learned model, so they don't count as a simple rule, but if they do as well as the network, we say so.
- **Go on to the real test only if** the middle of three runs is at least 15% better than the best rule on Laguna Beach, and no worse than the best rule on Laguna Beach with made-up sliding ground.
- This doesn't use up gate A's one retry, because the test areas are still untouched.
