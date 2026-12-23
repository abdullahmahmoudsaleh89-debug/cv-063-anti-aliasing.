"""Checks of the mathematics. The inputs here are synthetic test signals only."""
import numpy as np
import pytest
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from src.metrics import psnr, ssim
from src.model import (alias_share, decimate, gaussian_blur, gaussian_kernel, gaussian_response,
                       interpolation_matrix, nyquist_sigma, run_pipeline, split_at_nyquist, upsample)


def grating(size, cycles):
    """Vertical stripes with a given number of cycles across the image."""
    x = np.arange(size)
    return np.tile(128 + 100 * np.cos(2 * np.pi * cycles * x / size), (size, 1))


def main_frequency(row):
    spectrum = np.abs(np.fft.rfft(row - row.mean()))
    return int(np.argmax(spectrum))


@pytest.fixture
def noise_image():
    return np.random.default_rng(42).uniform(0, 255, (64, 96))


# ---- sampling theory ------------------------------------------------------
def test_course_question_1_3():
    """640 samples of 400 cycles look like 640 - 400 = 240 cycles."""
    x = np.arange(640)
    assert main_frequency(np.cos(2 * np.pi * 400 * x / 640)) == 240


@pytest.mark.parametrize("cycles, factor, expected", [
    (100, 2, 100),  # below the new limit of 128: kept
    (200, 2, 56),   # above it: folds to 256 - 200
    (120, 4, 8),    # close to fs = 128: folds to a very coarse stripe
    (60, 8, 4),
])
def test_decimation_folds_frequencies(cycles, factor, expected):
    small = decimate(grating(512, cycles), factor)
    assert main_frequency(small[0]) == expected


def test_representable_pattern_has_almost_no_alias():
    _, share = alias_share(grating(512, 40), 4)  # new limit: 64 cycles
    assert share < 0.5


def test_too_fine_pattern_is_almost_all_alias():
    _, share = alias_share(grating(512, 120), 4)
    assert share > 99.5


def test_border_jump_is_not_counted_as_aliasing():
    """A smooth ramp has no fine detail, although its left and right borders differ."""
    ramp = np.tile(np.linspace(0, 255, 256), (256, 1))
    assert alias_share(ramp, 4)[1] < 0.01


def test_constant_image_has_no_alias():
    assert alias_share(np.full((64, 64), 77.0), 4)[1] == 0


def test_split_and_alias_add_up(noise_image):
    low, high = split_at_nyquist(noise_image, 4)
    assert np.allclose(low + high, noise_image)
    alias, _ = alias_share(noise_image, 4)
    assert np.allclose(decimate(low, 4) + alias, decimate(noise_image, 4))


# ---- Gaussian filter ------------------------------------------------------
@pytest.mark.parametrize("sigma", [0.3, 1, 2, 4])
def test_kernel_is_normalised_and_symmetric(sigma):
    kernel = gaussian_kernel(sigma)
    assert kernel.sum() == pytest.approx(1)
    assert np.allclose(kernel, kernel[::-1])


@pytest.mark.parametrize("sigma", [1, 2, 4])
def test_measured_gain_matches_formula(sigma):
    """Blur a grating and compare its amplitude with exp(-2 pi^2 sigma^2 f^2)."""
    for cycles in (8, 32, 64):
        row = gaussian_blur(np.tile(np.cos(2 * np.pi * cycles * np.arange(512) / 512), (64, 1)), sigma)[32]
        gain = np.abs(row[100:400]).max()
        assert gain == pytest.approx(gaussian_response(cycles / 512, sigma), abs=2e-3)


@pytest.mark.parametrize("factor", [2, 4, 8])
def test_nyquist_sigma_gains(factor):
    sigma = nyquist_sigma(factor)
    assert sigma == factor / 2
    assert gaussian_response(1 / factor, sigma) == pytest.approx(np.exp(-np.pi ** 2 / 2))
    assert gaussian_response(1 / (2 * factor), sigma) == pytest.approx(np.exp(-np.pi ** 2 / 8))


@pytest.mark.parametrize("factor", [2, 4, 8])
def test_prefilter_removes_coarse_moire(factor):
    image = grating(512, 512 // factor - 4)
    without = run_pipeline(image, factor, 0).small
    with_filter = run_pipeline(image, factor, nyquist_sigma(factor)).small
    inner = slice(4, -4)  # ignore the reflected border
    assert np.ptp(without[:, inner]) > 190
    assert np.ptp(with_filter[:, inner]) < 5


# ---- up-sampling ----------------------------------------------------------
@pytest.mark.parametrize("method", ["bilinear", "bicubic"])
@pytest.mark.parametrize("factor", [2, 4, 8])
def test_upsampling_keeps_samples_in_place(noise_image, method, factor):
    small = decimate(noise_image, factor)
    large = upsample(small, factor, method)
    assert large.shape == noise_image.shape
    assert np.allclose(decimate(large, factor), small)
    assert np.allclose(interpolation_matrix(16, factor, method).sum(axis=1), 1)


def test_bicubic_reproduces_a_ramp():
    ramp = np.tile(np.arange(64.0), (64, 1))
    assert np.allclose(upsample(decimate(ramp, 4), 4)[:, 8:52], ramp[:, 8:52])


# ---- quality measures -----------------------------------------------------
def test_metrics_match_scikit_image(noise_image):
    other = gaussian_blur(noise_image, 1.0)
    assert psnr(noise_image, other) == pytest.approx(
        peak_signal_noise_ratio(noise_image, other, data_range=255))
    assert ssim(noise_image, other) == pytest.approx(
        structural_similarity(noise_image, other, data_range=255, gaussian_weights=True,
                              sigma=1.5, use_sample_covariance=False), abs=1e-9)


def test_identical_images():
    image = grating(64, 5)
    assert psnr(image, image) == float("inf")
    assert ssim(image, image) == pytest.approx(1)


# ---- invalid input --------------------------------------------------------
def test_invalid_input_is_rejected(noise_image):
    with pytest.raises(ValueError):
        run_pipeline(noise_image[:63], 4, 1)
    with pytest.raises(ValueError):
        run_pipeline(np.zeros((8, 8, 3)), 2, 1)
    with pytest.raises(ValueError):
        gaussian_kernel(-1)
    with pytest.raises(ValueError):
        upsample(noise_image, 2, "nearest-ish")
    with pytest.raises(ValueError):
        psnr(noise_image, noise_image[:-1])
