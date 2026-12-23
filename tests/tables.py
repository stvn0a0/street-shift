import numpy as np

from streetshift.dataset import Table


def made_up(n=20_000, seed=0, area="a"):
    """Matches whose spread is known: the first two wide_signs hold the 90% bar for both directions together."""
    rng = np.random.default_rng(seed)
    bar = rng.uniform(0.2, 1.2, (n, 2))
    inside_both = 1.9488  # a normal error stays within this many spreads 94.87% of the time, and 0.9487^2 = 0.90
    zeros = np.zeros((n, 2))
    return Table(x=np.arange(n), y=np.arange(n), area=np.full(n, area), block=np.array([f"{area}/{i // 100}" for i in range(n)]),
                 shift=zeros.copy(), true=zeros.copy(), error_m=rng.normal(size=(n, 2)) * bar / inside_both,
                 ratio=np.full(n, 3.0), back_px=np.full(n, 0.1), neighbor_px=np.full(n, 0.1), patch_a=None, patch_b=None,
                 score_map=None, wide=None, wide_signs=np.concatenate([bar, np.zeros((n, 4))], 1))
