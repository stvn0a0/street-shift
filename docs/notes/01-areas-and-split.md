# 1. Why the areas are split before anything else

**The idea.** A model can look brilliant on places it has already seen. So every hill area gets one job, and keeps it.

| Job | Areas | What happens there |
|---|---|---|
| Train | 6 | the network learns |
| Tune | 1 | picks which version of the network to keep |
| Calibrate | 2 | sets how wide the error bars are |
| Test | 4 | scored once |
| Spare | 2 | only if the test needs its one retry |

**Why split by whole area, not by patch?** Neighboring patches share the same sun, plants and photo errors. If one is in training and the one beside it is in the test, the test is half memorized. That's called leakage.

**Remember**
- One area, one job, decided before looking.
- Splitting by patch would leak. Splitting by place doesn't.

**Try it.** In `streetshift/areas.py`, move one area to another job and run `pytest tests/test_areas.py`. Why should that test fail loudly?
