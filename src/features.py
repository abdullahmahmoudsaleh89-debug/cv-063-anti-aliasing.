"""Fourier spectra used in the figures (Lecture 1)."""
import numpy as np


def dft_magnitude(image):
    """Centred magnitude of the normalised 2-D DFT, as in the lecture notes.

    I(u, v) = 1 / (Ncols Nrows) * sum I(x, y) exp(-i 2 pi (x u / Ncols + y v / Nrows)),
    so the centre value (DC term) equals the mean grey level.
    """
    image = np.asarray(image, dtype=np.float64)
    return np.abs(np.fft.fftshift(np.fft.fft2(image))) / image.size


def log_spectrum(image):
    """log10(1 + 1000 |I|): compresses the range so weak frequencies are visible."""
    return np.log10(1 + 1000 * dft_magnitude(image))
