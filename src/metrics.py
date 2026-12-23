"""PSNR and SSIM, written from their definitions."""
import numpy as np
from scipy.ndimage import convolve1d


def _check(reference, test):
    reference = np.asarray(reference, dtype=np.float64)
    test = np.asarray(test, dtype=np.float64)
    if reference.shape != test.shape:
        raise ValueError(f"shapes differ: {reference.shape} and {test.shape}")
    return reference, test


def psnr(reference, test, peak=255.0):
    """Peak signal-to-noise ratio in dB: 10 log10(peak^2 / MSE)."""
    reference, test = _check(reference, test)
    mse = np.mean((reference - test) ** 2)
    return float("inf") if mse == 0 else float(10 * np.log10(peak ** 2 / mse))


def ssim(reference, test, peak=255.0):
    """Mean structural similarity (Wang et al., 2004).

    11 x 11 Gaussian window with sigma = 1.5, K1 = 0.01, K2 = 0.03. The 5-pixel
    border, where the window leaves the image, is not averaged.
    """
    reference, test = _check(reference, test)
    if min(reference.shape) < 11:
        raise ValueError("SSIM needs images of at least 11 x 11 pixels")
    x = np.arange(-5, 6)
    window = np.exp(-(x ** 2) / (2 * 1.5 ** 2))
    window /= window.sum()

    def local_mean(array):
        return convolve1d(convolve1d(array, window, axis=0), window, axis=1)

    c1, c2 = (0.01 * peak) ** 2, (0.03 * peak) ** 2
    mean_r, mean_t = local_mean(reference), local_mean(test)
    var_r = local_mean(reference ** 2) - mean_r ** 2
    var_t = local_mean(test ** 2) - mean_t ** 2
    cov = local_mean(reference * test) - mean_r * mean_t
    score = ((2 * mean_r * mean_t + c1) * (2 * cov + c2)
             / ((mean_r ** 2 + mean_t ** 2 + c1) * (var_r + var_t + c2)))
    return float(score[5:-5, 5:-5].mean())
