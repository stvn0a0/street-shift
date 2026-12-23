"""Measure how far each patch of ground moved between two photos.

The score for every possible shift comes from one Fourier transform per patch. Edges are compared
instead of brightness, so different sun and color matter less.
"""

from dataclasses import dataclass

import numpy as np
import torch

WINDOW = 128
STEP = 64
SEARCH = 20
FINE = 10  # steps per pixel when refining the peak
NEAR = 3  # a rival peak must be further than this from the best one


@dataclass
class Matches:
    shift: np.ndarray  # (N, 2) pixels, east then south
    ratio: np.ndarray  # (N,) best score over the best score elsewhere; 0 if a patch is blank and nothing was measured
    score_map: np.ndarray  # (N, 41, 41) scores around the best shift, best = 1


def gradient_field(img: torch.Tensor) -> torch.Tensor:
    """Edges as complex numbers (east + i south), with strong edges toned down."""
    gx, gy = torch.zeros_like(img), torch.zeros_like(img)
    gx[:, 1:-1] = img[:, 2:] - img[:, :-2]
    gy[1:-1] = img[2:] - img[:-2]
    strength = torch.sqrt(gx**2 + gy**2) + 1e-3
    return torch.complex(gx, gy) / torch.sqrt(strength)


def parabola(left, mid, right):
    """How far the true top of a peak is from its highest sample, at most half a sample."""
    bend = left - 2 * mid + right
    flat = bend.abs() < 1e-12
    return torch.where(flat, 0.0, 0.5 * (left - right) / torch.where(flat, 1.0, bend)).clamp(-0.5, 0.5)


def refine(cross: torch.Tensor, east: torch.Tensor, south: torch.Tensor) -> torch.Tensor:
    """Read the score between pixels, every 0.1 pixel around the peak, then fit a parabola there.

    A parabola through whole-pixel scores alone is off by up to 0.07 pixel, because the peak is sharp.
    """
    wave = 2j * np.pi * torch.fft.fftfreq(WINDOW, device=cross.device)
    fine = torch.arange(-FINE, FINE + 1, device=cross.device) / FINE
    down = torch.exp((south[:, None] + fine[None])[:, :, None] * wave)
    across = torch.exp((east[:, None] + fine[None])[:, None, :] * wave[None, :, None])
    score = (down @ cross @ across).real
    side, n = 2 * FINE + 1, torch.arange(len(cross), device=cross.device)
    where = score[:, 1:-1, 1:-1].reshape(len(cross), -1).argmax(1)
    iy, ix = where // (side - 2) + 1, where % (side - 2) + 1
    top = score[n, iy, ix]
    dx = parabola(score[n, iy, ix - 1], top, score[n, iy, ix + 1])
    dy = parabola(score[n, iy - 1, ix], top, score[n, iy + 1, ix])
    return torch.stack([east + (ix - FINE + dx) / FINE, south + (iy - FINE + dy) / FINE], 1)


@torch.no_grad()
def match(a: np.ndarray, b: np.ndarray, xs, ys, batch: int = 512) -> Matches:
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    xs, ys = np.asarray(xs).astype(int), np.asarray(ys).astype(int)
    half, mid, size = WINDOW // 2, WINDOW // 2, 2 * SEARCH + 1
    h, w = a.shape
    if len(xs) and (min(xs.min(), ys.min()) < half or xs.max() > w - half or ys.max() > h - half):
        raise ValueError("patch reaches outside the photo")
    ga, gb = (gradient_field(torch.as_tensor(p, dtype=torch.float32, device=dev)) for p in (a, b))
    hann = torch.hann_window(WINDOW, device=dev)
    taper = hann[:, None] * hann[None]
    along = torch.arange(WINDOW, device=dev) - half
    offs = torch.arange(size, device=dev) - SEARCH
    shifts, ratios, maps = [], [], []
    for s in range(0, len(xs), batch):
        x = torch.as_tensor(xs[s : s + batch], device=dev)[:, None, None]
        y = torch.as_tensor(ys[s : s + batch], device=dev)[:, None, None]
        cols, rows = x + along[None, None], y + along[None, :, None]
        cross = torch.fft.fft2(gb[rows, cols] * taper) * torch.fft.fft2(ga[rows, cols] * taper).conj()
        cross = cross / cross.abs().clamp_min(1e-6) ** 0.6
        score = torch.fft.fftshift(torch.fft.ifft2(cross).real, dim=(1, 2))
        n = torch.arange(len(x), device=dev)
        inner = score[:, mid - SEARCH : mid + SEARCH + 1, mid - SEARCH : mid + SEARCH + 1]
        best, where = inner.reshape(len(x), -1).max(1)
        iy, ix = where // size, where % size
        py, px = iy + mid - SEARCH, ix + mid - SEARCH
        close = ((offs[None, :, None] + SEARCH - iy[:, None, None]).abs() <= NEAR) & (
            (offs[None, None] + SEARCH - ix[:, None, None]).abs() <= NEAR)
        second = inner.masked_fill(close, -torch.inf).amax((1, 2))
        around = score[n[:, None, None], py[:, None, None] + offs[None, :, None], px[:, None, None] + offs[None, None]]
        top = best.clamp_min(1e-12)
        blank = best <= 1e-9
        shifts.append(refine(cross, px - mid, py - mid).masked_fill(blank[:, None], 0).cpu())
        ratios.append((best / torch.maximum(second, 0.01 * top)).masked_fill(blank, 0).cpu())
        maps.append((around / top[:, None, None]).clamp(-1, 1).cpu())
    if not shifts:
        return Matches(np.zeros((0, 2)), np.zeros(0), np.zeros((0, size, size), np.float32))
    return Matches(torch.cat(shifts).numpy().astype(float), torch.cat(ratios).numpy().astype(float),
                   torch.cat(maps).numpy().astype(np.float32))
