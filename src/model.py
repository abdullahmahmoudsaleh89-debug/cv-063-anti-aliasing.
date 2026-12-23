"""The sampling pipeline: Gaussian pre-filter, decimation, up-sampling.

Everything is written with NumPy so that each step can be explained.

Notation: s is the down-sampling factor, frequencies are in cycles per pixel of
the ORIGINAL image, so the original Nyquist limit is 0.5 and the limit after
keeping every s-th pixel is 1 / (2 s).
"""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import convolve1d

from src.config import NYQUIST_RATIO


# --------------------------------------------------------------------------
# Gaussian pre-filter (Lecture 2)
# --------------------------------------------------------------------------
def gaussian_kernel(sigma, truncate=4.0):
    """Sampled 1-D Gaussian, cut at truncate*sigma and normalised to sum 1."""
    if sigma < 0:
        raise ValueError("sigma must be >= 0")
    if sigma == 0:
        return np.ones(1)
    radius = max(1, int(np.ceil(truncate * sigma)))
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-(x ** 2) / (2 * sigma ** 2))
    return kernel / kernel.sum()


def gaussian_blur(image, sigma):
    """Separable Gaussian smoothing: columns first, then rows. Borders reflect."""
    image = np.asarray(image, dtype=np.float64)
    if sigma == 0:
        return image.copy()
    kernel = gaussian_kernel(sigma)
    return convolve1d(convolve1d(image, kernel, axis=0, mode="reflect"),
                      kernel, axis=1, mode="reflect")


def gaussian_response(frequency, sigma):
    """Gain of a Gaussian at a frequency: H(f) = exp(-2 pi^2 sigma^2 f^2)."""
    return np.exp(-2 * (np.pi * sigma * np.asarray(frequency, dtype=np.float64)) ** 2)


def nyquist_sigma(factor):
    """Sigma from the Nyquist rule, sigma = s / 2.

    Nyquist: fs >= 2 fmax. Keeping every s-th pixel lowers fs from 1 to 1/s, so
    only f <= 1/(2s) survives. A frequency f above that limit folds to |1/s - f|.
    The worst case for moire is f close to 1/s, because it folds to almost 0 and
    is seen as a wide false stripe. With sigma = s/2 the Gaussian gain is

        H(1/s)    = exp(-pi^2 / 2) = 0.007   (coarse moire almost removed)
        H(1/(2s)) = exp(-pi^2 / 8) = 0.291   (gain at the new Nyquist limit)

    and both values are the same for every factor s.
    """
    return NYQUIST_RATIO * factor


# --------------------------------------------------------------------------
# Down-sampling and up-sampling
# --------------------------------------------------------------------------
def decimate(image, factor):
    """Keep every factor-th pixel, starting from pixel (0, 0)."""
    if factor < 1 or int(factor) != factor:
        raise ValueError("factor must be a positive integer")
    return np.asarray(image, dtype=np.float64)[::factor, ::factor]


def cubic_weight(t, a=-0.5):
    """Keys cubic convolution kernel."""
    t = np.abs(t)
    near = (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1
    far = a * t ** 3 - 5 * a * t ** 2 + 8 * a * t - 4 * a
    return np.where(t <= 1, near, np.where(t < 2, far, 0.0))


def interpolation_matrix(n_small, factor, method="bicubic"):
    """Matrix W (n_small*factor, n_small) such that large = W @ small.

    Output pixel x lies at position x / factor on the small grid. This matches
    decimate(): output pixel k*factor is exactly small pixel k, so there is no
    half-pixel shift that would lower PSNR for the wrong reason.
    """
    position = np.arange(n_small * factor) / factor
    base = np.floor(position).astype(int)
    if method == "bilinear":
        offsets, weight = (0, 1), lambda t: np.maximum(0.0, 1 - np.abs(t))
    elif method == "bicubic":
        offsets, weight = (-1, 0, 1, 2), cubic_weight
    else:
        raise ValueError(f"unknown method: {method}")
    matrix = np.zeros((position.size, n_small))
    rows = np.arange(position.size)
    for offset in offsets:
        column = np.clip(base + offset, 0, n_small - 1)  # replicate the border
        np.add.at(matrix, (rows, column), weight(position - (base + offset)))
    return matrix


def upsample(small, factor, method="bicubic"):
    """Separable interpolation back to the original grid."""
    small = np.asarray(small, dtype=np.float64)
    rows = interpolation_matrix(small.shape[0], factor, method)
    cols = interpolation_matrix(small.shape[1], factor, method)
    return rows @ small @ cols.T


# --------------------------------------------------------------------------
# Measuring aliasing directly
# --------------------------------------------------------------------------
def split_at_nyquist(image, factor):
    """Split an image with the DFT into (representable, too fine) parts.

    representable: |fx| and |fy| both below 1/(2s).  too fine: everything else.

    The DFT treats the image as periodic, so a jump between opposite borders
    would count as fine detail. The image is therefore mirrored to twice its
    size first, which is also the border rule used by gaussian_blur().
    """
    image = np.asarray(image, dtype=np.float64)
    rows, cols = image.shape
    mirrored = np.pad(image, ((0, rows), (0, cols)), mode="symmetric")
    fy = np.abs(np.fft.fftfreq(2 * rows))[:, None]
    fx = np.abs(np.fft.fftfreq(2 * cols))[None, :]
    keep = np.maximum(fy, fx) < 1 / (2 * factor)
    low = np.fft.ifft2(np.fft.fft2(mirrored) * keep).real[:rows, :cols]
    return low, image - low


def alias_share(filtered, factor):
    """Return (alias image, alias share in percent) for a filtered image.

    Decimation is linear, so decimate(J) = decimate(low) + decimate(high).
    The second term should not exist in the small image: it is the aliasing.
    The share is its energy divided by the energy of both parts (mean removed).
    """
    low, high = split_at_nyquist(filtered, factor)
    alias = decimate(high, factor)
    signal = decimate(low, factor)
    alias_energy = float(np.sum(alias ** 2))
    signal_energy = float(np.sum((signal - signal.mean()) ** 2))
    total = alias_energy + signal_energy
    # A constant image leaves only rounding noise, which is not aliasing.
    if total <= 1e-12 * max(1.0, float(np.sum(signal ** 2))):
        return alias, 0.0
    return alias, 100 * alias_energy / total


@dataclass
class PipelineResult:
    filtered: np.ndarray
    small: np.ndarray
    restored: np.ndarray
    alias: np.ndarray
    alias_percent: float


def run_pipeline(image, factor, sigma, method="bicubic"):
    """Pre-filter -> decimate -> up-sample. sigma = 0 is the baseline."""
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("run_pipeline expects a grey image (2-D array)")
    if any(side % factor for side in image.shape):
        raise ValueError(f"image size {image.shape} is not divisible by {factor}")
    filtered = gaussian_blur(image, sigma)
    small = decimate(filtered, factor)
    restored = np.clip(upsample(small, factor, method), 0, 255)
    alias, alias_percent = alias_share(filtered, factor)
    return PipelineResult(filtered, small, restored, alias, alias_percent)
