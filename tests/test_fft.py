import numpy as np

from core.build import library


def run(image, inverse=False):
    data = np.ascontiguousarray(image, np.complex64)
    library().street_fft2(data.ctypes.data, int(inverse))
    return data


def images(n):
    rng = np.random.default_rng(1)
    return (rng.normal(size=(n, 2, 128, 128)) * [[[1]], [[1j]]]).sum(1).astype(np.complex64)


def test_fft2_matches_numpy():
    for image in images(20):
        right = np.fft.fft2(image)
        assert np.abs(run(image.copy()) - right).max() < 1e-4 * np.abs(right).max()


def test_round_trip():
    for image in images(5):
        assert np.abs(run(run(image.copy()), inverse=True) - image).max() < 1e-5


def test_one_wave_gives_one_peak():
    across = np.exp(2j * np.pi * 5 * np.arange(128) / 128)
    out = np.abs(run(np.tile(across, (128, 1))))
    assert np.unravel_index(out.argmax(), out.shape) == (0, 5)
    assert out[0, 5] > 0.9999 * out.sum() / 1.01 and abs(out[0, 5] - 128 * 128) < 1
