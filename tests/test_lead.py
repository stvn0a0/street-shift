import numpy as np

from eval.early_look import TRAIN, lead
from streetshift.areas import AREAS


def field(noise, seed=0):
    """Matches whose real error is known, and a judge that sees it through some noise."""
    rng = np.random.default_rng(seed)
    miss = np.random.default_rng(1).exponential(1.0, 4000)
    return miss, np.repeat(np.arange(40), 100), np.log(miss) + rng.normal(0, noise, 4000)


def test_a_tie_goes_to_the_trees():
    miss, block, trees = field(1.0, 2)
    networks = {f"network {i}": field(1.0, 10 + i)[2] for i in range(3)}
    assert lead(miss, block, trees, networks)[0] == "trees"


def test_the_middle_network_leads_when_clearly_better():
    miss, block, trees = field(2.5, 2)
    networks = {"network 0": field(0.1)[2], "network 1": field(0.5)[2], "network 2": field(3.0)[2]}
    assert lead(miss, block, trees, networks)[0] == "network 1"


def test_one_lucky_run_is_not_enough():
    miss, block, trees = field(1.0, 2)
    networks = {"network 0": field(0.0)[2], "network 1": field(2.5, 3)[2], "network 2": field(3.0, 4)[2]}
    assert lead(miss, block, trees, networks)[0] == "trees"


def test_training_uses_every_training_area_and_no_other():
    assert set(TRAIN) == {a.name for a in AREAS if a.split == "train"} and len(TRAIN) == 6
