import numpy as np

from eval.gate_a import p90_kept


def test_p90_kept_exact():
    error = np.arange(1.0, 11)
    assert p90_kept(error, risk=error) == np.quantile([1, 2, 3, 4, 5, 6], 0.9)
    assert p90_kept(error, risk=-error) == np.quantile([5, 6, 7, 8, 9, 10], 0.9)


def world(gain_in, blocks=40, per=50, seed=0):
    """Matches in blocks. The rival is blind; the network ranks perfectly inside the blocks in gain_in."""
    from eval.gate_a import gate

    rng = np.random.default_rng(seed)
    block = np.repeat([f"a/{i}/0" for i in range(blocks)], per)
    miss = np.where(rng.random(blocks * per) < 0.2, 5.0, 0.3) * rng.uniform(0.8, 1.2, blocks * per)
    blind = {f"rule {i}": np.random.default_rng(100 + i).random(len(miss)) for i in range(3)}
    network = blind["rule 0"].copy()
    good = np.isin(block, [f"a/{i}/0" for i in gain_in])
    network[good] = miss[good]
    return gate(miss, block, blind, network, n_boot=300)


def test_equal_methods_do_not_pass():
    from eval.gate_a import gate

    rng = np.random.default_rng(0)
    miss, risk = rng.random(2000), rng.random(2000)
    result = gate(miss, np.repeat(np.arange(40).astype(str), 50), {"best": risk}, risk, n_boot=200)
    assert result.gain == 0 and not result.passed


def test_clear_winner_passes():
    result = world(range(40))
    assert result.passed and result.gain > 0.5 and result.low > 0


def test_resamples_blocks():
    assert not world([3]).passed


def test_a_small_steady_gain_is_not_enough():
    from eval.gate_a import gate

    rng = np.random.default_rng(1)
    miss = rng.random(8000)
    rule = miss + rng.normal(0, 0.10, 8000)
    network = miss + rng.normal(0, 0.05, 8000)
    result = gate(miss, np.repeat(np.arange(80).astype(str), 100), {"rule": rule}, network, n_boot=200)
    assert 0 < result.gain < 0.2 and result.low > 0 and not result.passed


def test_compares_with_the_strongest_rule():
    from eval.gate_a import gate

    rng = np.random.default_rng(2)
    miss = rng.random(2000)
    result = gate(miss, np.repeat(np.arange(40).astype(str), 50), {"weak": rng.random(2000), "strong": miss}, miss, n_boot=100)
    assert result.rival == "strong" and result.gain == 0
