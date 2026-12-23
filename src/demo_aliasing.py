"""Aliasing on a SYNTHETIC pattern whose true content is known exactly.

    python src/demo_aliasing.py

This needs no dataset. It is a check of the theory and a quick live demo; it is
not part of the measured results. Writes results/synthetic_zone_plate.png.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import RESULTS_DIR  # noqa: E402
from src.features import dft_magnitude  # noqa: E402
from src.model import decimate, gaussian_response, nyquist_sigma, run_pipeline  # noqa: E402
from src.plotting import plt, show_grey  # noqa: E402


def zone_plate(size=512, max_frequency=0.4):
    """Rings whose frequency grows from 0 at the centre to max_frequency at the edge."""
    axis = np.arange(size) - size // 2
    r2 = axis[:, None] ** 2 + axis[None, :] ** 2
    return 127.5 + 127.5 * np.cos(2 * np.pi * max_frequency / size * r2)


def folding_example(size=512, cycles=120, factor=4):
    """Stripes above the new Nyquist limit: predicted and measured frequency."""
    x = np.arange(size)
    stripes = np.tile(127.5 + 100 * np.cos(2 * np.pi * cycles * x / size), (size, 1))
    small = decimate(stripes, factor)
    row = dft_magnitude(small)[small.shape[0] // 2]
    row[small.shape[1] // 2] = 0  # ignore the DC term
    measured = abs(int(np.argmax(row)) - small.shape[1] // 2)
    return {"cycles": cycles, "samples": small.shape[1], "limit": small.shape[1] // 2,
            "predicted": abs(small.shape[1] - cycles), "measured": measured}


def main():
    result = folding_example()
    print(f"{result['cycles']} cycles sampled with {result['samples']} pixels "
          f"(limit {result['limit']} cycles):")
    print(f"  predicted |fs - f| = {result['predicted']} cycles, measured = {result['measured']} cycles")

    factor = 4
    sigma = nyquist_sigma(factor)
    print(f"Nyquist rule for s = {factor}: sigma = {sigma:g}, "
          f"gain at 1/s = {gaussian_response(1 / factor, sigma):.4f}, "
          f"gain at 1/(2s) = {gaussian_response(1 / (2 * factor), sigma):.3f}")

    image = zone_plate()
    baseline = run_pipeline(image, factor, 0)
    filtered = run_pipeline(image, factor, sigma)
    figure, axes = plt.subplots(1, 3, figsize=(9.6, 3.6), layout="constrained")
    show_grey(axes[0], image, "Synthetic pattern, 512 × 512")
    show_grey(axes[1], baseline.small,
              f"Every 4th pixel, no filter\naliasing share {baseline.alias_percent:.1f} %")
    show_grey(axes[2], filtered.small,
              f"Gaussian σ = {sigma:g}, then every 4th pixel\naliasing share {filtered.alias_percent:.1f} %")
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / "synthetic_zone_plate.png"
    figure.savefig(path)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
