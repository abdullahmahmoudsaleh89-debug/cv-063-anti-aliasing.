"""Convert the raw images to 8-bit grey and describe them.

Writes data/processed/<image>.png, results/dataset_summary.csv and
results/sample_images.png.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import FACTORS, IMAGES, PROCESSED_DIR, RAW_DIR, RESULTS_DIR  # noqa: E402


def to_grey(array):
    """Return a float grey image in 0..255 (colour uses the ITU-R 601 weights)."""
    array = np.asarray(array)
    if array.dtype != np.uint8:
        raise ValueError(f"expected an 8-bit image, got {array.dtype}")
    if array.ndim == 2:
        return array.astype(np.float64)
    if array.ndim == 3 and array.shape[2] >= 3:
        return array[..., :3].astype(np.float64) @ np.array([0.299, 0.587, 0.114])
    raise ValueError(f"unsupported image shape {array.shape}")


def energy_above(image, frequency):
    """Percentage of the image variance at |fx| or |fy| >= frequency (cycles/pixel).

    With frequency = 1/(2s) this is the energy that cannot be represented after
    down-sampling by s, so it is what aliases when no filter is used.
    """
    power = np.abs(np.fft.fft2(image - image.mean())) ** 2
    fy = np.abs(np.fft.fftfreq(image.shape[0]))[:, None]
    fx = np.abs(np.fft.fftfreq(image.shape[1]))[None, :]
    total = power.sum()
    if total == 0:
        return 0.0
    return float(100 * power[np.maximum(fy, fx) >= frequency].sum() / total)


def load_processed(stem):
    """Load one prepared grey image as float64."""
    path = PROCESSED_DIR / f"{stem}.png"
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python src/prepare_data.py")
    return np.asarray(Image.open(path), dtype=np.float64)


def load_all():
    """Return {stem: grey image} for the six project images."""
    return {stem: load_processed(stem) for stem in IMAGES}


def prepare():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for stem, (name, _) in IMAGES.items():
        path = RAW_DIR / f"{stem}.tiff"
        if not path.exists():
            raise SystemExit(f"{path} is missing. Run: python data/download_data.py")
        with Image.open(path) as raw:
            mode = raw.mode
            grey = np.rint(to_grey(np.asarray(raw))).astype(np.uint8)
        if any(side % max(FACTORS) for side in grey.shape):
            raise SystemExit(f"{stem}: size {grey.shape} is not divisible by {max(FACTORS)}")
        Image.fromarray(grey).save(PROCESSED_DIR / f"{stem}.png")
        row = {"image": stem, "name": name, "height": grey.shape[0], "width": grey.shape[1],
               "original_mode": mode, "mean": round(float(grey.mean()), 2),
               "std": round(float(grey.std()), 2)}
        for factor in FACTORS:
            row[f"energy_above_nyquist_x{factor}_percent"] = round(
                energy_above(grey.astype(np.float64), 1 / (2 * factor)), 2)
        rows.append(row)

    with open(RESULTS_DIR / "dataset_summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def plot_samples():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 3, figsize=(9, 6.4), layout="constrained")
    for axis, (stem, image) in zip(axes.flat, load_all().items()):
        axis.imshow(image, cmap="gray", vmin=0, vmax=255)
        axis.set_title(f"{IMAGES[stem][0]} ({stem})\n{image.shape[1]} × {image.shape[0]}", fontsize=10)
        axis.axis("off")
    figure.savefig(RESULTS_DIR / "sample_images.png", dpi=150)
    plt.close(figure)


if __name__ == "__main__":
    for item in prepare():
        print(item)
    plot_samples()
