"""Parameter study: which Gaussian sigma works best for each factor?

There is no network to train here. The only free parameter is sigma, so this
script tests every value in config.SIGMA_RATIOS on the six images and writes

    results/sigma_sweep.csv    PSNR, SSIM and aliasing share for every setting
    results/sigma_tuned.csv    sigma tuned by leave-one-image-out

Leave-one-image-out: the sigma used for an image is chosen on the other five,
so the tuned result in the final table never uses its own test image.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import FACTORS, IMAGES, RESULTS_DIR, SIGMA_RATIOS  # noqa: E402
from src.metrics import psnr, ssim  # noqa: E402
from src.model import run_pipeline  # noqa: E402
from src.prepare_data import load_all  # noqa: E402


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure(image, factor, ratio):
    """Run one setting and return its three measurements."""
    result = run_pipeline(image, factor, ratio * factor)
    return {"psnr": psnr(image, result.restored), "ssim": ssim(image, result.restored),
            "alias_percent": result.alias_percent}


def sweep(images):
    rows = []
    for stem, image in images.items():
        for factor in FACTORS:
            for ratio in SIGMA_RATIOS:
                values = measure(image, factor, ratio)
                rows.append({"image": stem, "factor": factor, "sigma_over_s": ratio,
                             "sigma": round(ratio * factor, 4),
                             **{key: round(value, 4) for key, value in values.items()}})
    return rows


def best_ratio(rows, factor, stems, metric="psnr"):
    """Ratio with the highest mean metric over the given images."""
    means = [np.mean([row[metric] for row in rows if row["factor"] == factor
                      and row["sigma_over_s"] == ratio and row["image"] in stems])
             for ratio in SIGMA_RATIOS]
    return SIGMA_RATIOS[int(np.argmax(means))]


def tune_leave_one_out(rows):
    tuned = []
    for factor in FACTORS:
        for held_out in IMAGES:
            others = [stem for stem in IMAGES if stem != held_out]
            ratio = best_ratio(rows, factor, others)
            tuned.append({"image": held_out, "factor": factor, "sigma_over_s": ratio,
                          "sigma": round(ratio * factor, 4)})
    return tuned


def main():
    rows = sweep(load_all())
    write_csv(RESULTS_DIR / "sigma_sweep.csv", rows)
    write_csv(RESULTS_DIR / "sigma_tuned.csv", tune_leave_one_out(rows))
    print("Best sigma / s over all six images")
    for factor in FACTORS:
        print(f"  s = {factor}: PSNR {best_ratio(rows, factor, IMAGES):.2f}, "
              f"SSIM {best_ratio(rows, factor, IMAGES, 'ssim'):.2f}")


if __name__ == "__main__":
    main()
