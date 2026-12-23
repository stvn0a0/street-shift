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

## Second early look: result

**Verdict: a near miss. The middle run is 14.0% better than the best rule; the line was 15%. Work stopped here.** The sliding-ground condition was met.

90th-percentile miss among the most trusted 60%, Laguna Beach:

| Method | Still hills | Made-up sliding ground |
|---|---|---|
| Neighbors | 0.86 m | 0.87 m |
| Logistic with the wider view (best rule) | 0.79 m | 0.80 m |
| Network, 3 runs | 0.67, 0.68, 0.68 m | 0.68, 0.69, 0.70 m |
| Boosted trees | 0.67 m | 0.68 m |
| Knowing every error (the limit) | 0.59 m | 0.59 m |

Gain over the best rule on still hills: runs 15.0%, 14.0%, 13.3%; trees 15.4%.

- **The wider view was the missing piece.** Large errors fell from 0.86 to 0.68 m, and the gain holds on sliding ground.
- **Boosted trees do as well as the network** with nine numbers and no photos. So far, looking at the photos adds nothing measurable.
- **The network overfits.** Its best checkpoint comes after 3 or 4 of 8 passes, while the training loss keeps falling. More kinds of hills may help it; the other three training areas weren't used yet.
- **The 20% line is close to the ceiling here.** A perfect method would be about 25% better than the best rule.

## Third early look: the plan, written before running it

I chose to train on all six training areas and compare again on Laguna Beach. The settings, the 60% kept and the 20% test line stay the same.

- **Which model leads:** the boosted trees, unless the network's middle run (by gain) has smaller large errors than the trees on still hills and the 95% interval for that difference is entirely above zero. A tie goes to the trees, because they are simpler.
- **Go on to the real test only if** the leading model is at least 15% better than the best simple rule on still hills, and no worse than it on made-up sliding ground.
- The model that doesn't lead is still reported in the real test, but it doesn't decide the result.
- Laguna Beach has now been looked at three times, so its numbers are for steering only. The four test areas stay undownloaded until the leading model is frozen.

### Third early look: result

**Verdict: go on to the real test, with the boosted trees as the leading model.**

| Method, Laguna Beach, most trusted 60% | Still hills | Made-up sliding ground |
|---|---|---|
| Logistic (best simple rule) | 0.79 m | 0.80 m |
| Boosted trees | 0.66 m, 15.9% better (12.6 to 18.9) | 0.68 m, 14.1% better |
| Network, 3 runs | 0.66, 0.66, 0.67 m; 16.3, 16.8, 15.3% better | 0.67, 0.67, 0.68 m |
| Perfect | 0.59 m | 0.59 m |

- The middle network run against the trees: 0.5% better, interval -1.1 to 2.5%. That is a tie, so the simpler trees lead.
- Doubling the training areas moved the network from about 14% to 16% and the trees from 15.4% to 15.9%. More areas of the same kind probably won't add much.
- The real test needs 20%. On this area even perfect knowledge gives about 25%, so a miss is likely.
