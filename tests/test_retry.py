import numpy as np

from eval.retry import RETRY_TRAIN, SPARE, judged
from streetshift.areas import AREAS


def test_retry_trains_on_train_and_used_test_areas_only():
    split = {a.name: a.split for a in AREAS}
    assert len(RETRY_TRAIN) == 10 and {split[n] for n in RETRY_TRAIN} == {"train", "test"}
    assert len(SPARE) == 2 and {split[n] for n in SPARE} == {"spare"}
    assert not set(RETRY_TRAIN) & set(SPARE)


def test_the_run_with_the_lowest_loss_is_judged():
    assert judged({"network 0": -1.01, "network 1": -1.03, "network 2": np.float64(-1.02)}) == "network 1"
