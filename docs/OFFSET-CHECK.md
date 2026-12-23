# Where does the 1.2 m offset come from? Result, 2026-12-22

**Verdict: FAIL by the line written beforehand** (`offset-check/PROTOCOL.md`). The error can't be fully removed without GPS, so the pitch must be built around it.

| Test (2022 to 2024 photos) | Needed | Got |
|---|---|---|
| Left-out stable blocks within 0.5 m | 90% | 85% |
| Steady offset at moving markers | 0.5 m or less | 0.96 m |
| Typical (median) error at those markers | 1.0 m or less | 1.42 m |

Half of the markers were opened (18, of which 16 moved over 1 m and 7 passed the matcher's confidence rule, in 6 map cells). The other 18, in the odd 400 m cells, are **sealed** for the real project. The research before this project had already read all of them. The first run was invalid (survey tables misread, 7 markers) and was rerun with the same rules.

## What was ruled out
- **The matcher is not biased.** Known shifts put into the real photo came back within 0.03 m.
- **The photos are not lined up wrongly as a whole.** Median shift on stable ground: 0.08 m east, 0.06 m south.
- **The earlier "1.2 m too little southward motion" did not reproduce.** Here the steady southward part is 0.45 m on the 7 confident markers and 0.16 m on all 16. Cause of the difference not traced.

## What was found
- **Most of the error is sideways (east-west).** Over all 16 moving markers the typical miss is about 0.25 m southward and about 1.1 m east-west, with six east-west misses of 2.4 to 6.3 m. Noticed after opening GPS, so it must be confirmed on the sealed markers.
- **Same pattern without GPS.** On stable ground, east-west leftovers are about 2.5 to 4 times the north-south ones in all four photo pairs from 2016 to 2024.
- **It is not shown to be a fixed height error.** Pairs that share no photo show almost no agreement (r = -0.01, -0.01, 0.24; the line was 0.4 in two of three). Pairs that share a photo move oppositely, so each photo brings its own sideways error.
- **Large areas look right, single small patches don't.** Medians over 400 m cells give a smooth field, mostly southward by 3 to 5 m in the moving core.

Best guess, not proven: the planes flew north-south, so anything whose height is wrong or missing in the ground model (roofs, trees, changed ground) leans east-west, by a different amount in each photo. If so, roofs are the worst thing to match and roads the best.

## What this means for the plan
1. Error bars must be separate for north-south and east-west.
2. Error bars learned only on stable ground would be too small: stable leftovers east-west are 0.86 m at the 90% point, but errors inside the slide reach several metres.
3. The confidence rule used here (peak ratio) is poor: it kept a 2.5 m error and threw out several good matches. Learning when to trust a match is the real problem.
4. The first screen should show a road or ground patch, not a roof, until the lean guess is tested.
5. Speed is not a problem: matching about 19,000 patches takes seconds on the GPU with plain PyTorch, so a CUDA version doesn't earn its place.
