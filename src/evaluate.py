"""Final table and figures. Run src/train.py first.

Methods compared for every image and factor:
    none      keep every s-th pixel, no filter (baseline)
    nyquist   Gaussian pre-filter with sigma = s / 2 (Nyquist rule)
    tuned     Gaussian pre-filter with sigma chosen on the other five images
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import FACTORS, IMAGES, NYQUIST_RATIO, RESULTS_DIR, SIGMA_RATIOS  # noqa: E402
from src.features import log_spectrum  # noqa: E402
from src.metrics import psnr  # noqa: E402
from src.model import run_pipeline  # noqa: E402
from src.plotting import AQUA, BLUE, INK, MUTED, ORANGE, plt, show_grey, show_spectrum  # noqa: E402
from src.prepare_data import load_all  # noqa: E402
from src.train import measure, write_csv  # noqa: E402

METHODS = ("none", "nyquist", "tuned")
MEASURES = ("psnr", "ssim", "alias_percent")


def read_csv(name):
    path = RESULTS_DIR / name
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python src/train.py")
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for key in row:
            if key == "factor":
                row[key] = int(row[key])
            elif key not in ("image", "name", "method"):
                row[key] = float(row[key])
    return rows


# ---- tables ---------------------------------------------------------------
def table_by_image(images):
    tuned = {(r["image"], r["factor"]): r["sigma_over_s"] for r in read_csv("sigma_tuned.csv")}
    rows = []
    for stem, image in images.items():
        for factor in FACTORS:
            ratios = {"none": 0.0, "nyquist": NYQUIST_RATIO, "tuned": tuned[stem, factor]}
            for method in METHODS:
                values = measure(image, factor, ratios[method])
                rows.append({"image": stem, "name": IMAGES[stem][0], "factor": factor,
                             "method": method, "sigma": round(ratios[method] * factor, 4),
                             "psnr": round(values["psnr"], 2), "ssim": round(values["ssim"], 4),
                             "alias_percent": round(values["alias_percent"], 2)})
    return rows


def table_summary(rows, skip=()):
    """Mean over the images, optionally leaving some out."""
    rows = [r for r in rows if r["image"] not in skip]
    summary = []
    for factor in FACTORS:
        for method in METHODS:
            group = [r for r in rows if r["factor"] == factor and r["method"] == method]
            summary.append({"factor": factor, "method": method,
                            **{f"mean_{m}": round(float(np.mean([r[m] for r in group])), 4)
                               for m in MEASURES}})
    return summary


def table_grid_position(image):
    """Does the result depend on which pixel the sampling starts from?

    The ruler has one-pixel lines every 16 pixels starting at pixel 0, so
    keeping pixels 0, s, 2s, ... hits every line. Starting one pixel later
    misses them all. np.roll moves the start without changing the pattern.
    """
    rows = []
    for factor in FACTORS:
        for start in (0, 1):
            shifted = np.roll(image, (-start, -start), axis=(0, 1))
            for method, ratio in (("none", 0.0), ("nyquist", NYQUIST_RATIO)):
                result = run_pipeline(shifted, factor, ratio * factor)
                rows.append({"factor": factor, "first_pixel": start, "method": method,
                             "psnr": round(psnr(shifted, result.restored), 2),
                             "mean_original": round(float(shifted.mean()), 1),
                             "mean_small": round(float(result.small.mean()), 1)})
    return rows


# ---- figures --------------------------------------------------------------
def plot_sigma_curves():
    rows = read_csv("sigma_sweep.csv")
    panels = [("psnr", "Mean PSNR (dB), higher is better"), ("ssim", "Mean SSIM, higher is better"),
              ("alias_percent", "Mean aliasing share (%), lower is better")]
    figure, axes = plt.subplots(1, 3, figsize=(11, 3.6), layout="constrained")
    for axis, (metric, title) in zip(axes, panels):
        for factor, colour, marker in zip(FACTORS, (BLUE, ORANGE, AQUA), "os^"):
            means = [np.mean([r[metric] for r in rows if r["factor"] == factor
                              and r["sigma_over_s"] == ratio]) for ratio in SIGMA_RATIOS]
            axis.plot(SIGMA_RATIOS, means, color=colour, marker=marker, markersize=5, label=f"s = {factor}")
        axis.axvline(NYQUIST_RATIO, color=INK, linewidth=1, linestyle="--", label="Nyquist rule, σ = s/2")
        axis.set_title(title)
        axis.set_xlabel("σ / s   (0 = no filter)")
        axis.grid(axis="y")
        axis.set_axisbelow(True)
    figure.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=4)
    figure.savefig(RESULTS_DIR / "sigma_curves.png")
    plt.close(figure)


def plot_spectra(images, stem, factor=4):
    """FFT magnitude before and after down-sampling, without and with the filter."""
    image = images[stem]
    none = run_pipeline(image, factor, 0)
    nyquist = run_pipeline(image, factor, NYQUIST_RATIO * factor)
    limit = 1 / (2 * factor)
    spectra = [log_spectrum(a) for a in (image, nyquist.filtered, none.small, nyquist.small)]
    vmax = np.percentile(spectra[0], 99.9)
    figure, axes = plt.subplots(1, 4, figsize=(12, 3.5), layout="constrained")
    titles = ["Before: original", f"Original after Gaussian σ = {NYQUIST_RATIO * factor:g}",
              f"After 1/{factor}, no filter", f"After 1/{factor}, with filter"]
    for axis, spectrum, title, extent in zip(axes, spectra, titles, (0.5, 0.5, limit, limit)):
        show_spectrum(axis, spectrum, title, vmax, extent)
        if extent == 0.5:
            axis.add_patch(plt.Rectangle((-limit, -limit), 2 * limit, 2 * limit,
                                         fill=False, edgecolor=ORANGE, linewidth=1.5))
    figure.supxlabel("cycles / pixel of the original image; orange square = new Nyquist limit",
                     fontsize=10, color=MUTED)
    figure.suptitle(f"{IMAGES[stem][0]}: log FFT magnitude", fontsize=11)
    figure.savefig(RESULTS_DIR / f"spectra_{stem}.png")
    plt.close(figure)


def strongest_alias_crop(alias, size):
    """Top-left corner of the size x size window with the most aliasing energy."""
    total = np.pad(alias ** 2, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    window = total[size:, size:] - total[:-size, size:] - total[size:, :-size] + total[:-size, :-size]
    return np.unravel_index(np.argmax(window), window.shape)


def plot_moire(images, stems, factor=4, crop=48, filename="moire_examples.png"):
    """Close-ups. The crop is chosen by the code: the window with the most aliasing."""
    figure, axes = plt.subplots(len(stems), 4, figsize=(10, 2.65 * len(stems)),
                                layout="constrained", squeeze=False)
    titles = ["Original", f"1/{factor}, no filter", f"1/{factor}, Gaussian σ = {NYQUIST_RATIO * factor:g}",
              "Aliasing removed by the filter"]
    for row, stem in enumerate(stems):
        image = images[stem]
        none = run_pipeline(image, factor, 0)
        nyquist = run_pipeline(image, factor, NYQUIST_RATIO * factor)
        size = min(crop, min(none.small.shape))
        y, x = strongest_alias_crop(none.alias, size)
        small_window = np.s_[y:y + size, x:x + size]
        window = np.s_[y * factor:(y + size) * factor, x * factor:(x + size) * factor]
        difference = none.alias - nyquist.alias
        for column, (picture, low, high) in enumerate([
                (image[window], 0, 255), (none.small[small_window], 0, 255),
                (nyquist.small[small_window], 0, 255), (difference[small_window], -100, 100)]):
            show_grey(axes[row, column], picture, titles[column] if row == 0 else "", low, high)
        axes[row, 0].set_ylabel(IMAGES[stem][0], color=INK)
    figure.savefig(RESULTS_DIR / filename)
    plt.close(figure)


def plot_report_figure(images, stem="5.1.13", factor=4, window=np.s_[44:156, 108:220]):
    """One figure for the report: close-ups on top, their spectra below."""
    image = images[stem]
    limit = 1 / (2 * factor)
    small_window = tuple(slice(part.start // factor, part.stop // factor) for part in window)
    tuned = next(r["sigma_over_s"] for r in read_csv("sigma_tuned.csv")
                 if r["image"] == stem and r["factor"] == factor)
    ratios = (0.0, NYQUIST_RATIO, tuned)
    small = [run_pipeline(image, factor, ratio * factor).small for ratio in ratios]
    titles = [f"(a) Original {IMAGES[stem][0].lower()}", f"(b) 1/{factor}, no filter",
              f"(c) 1/{factor}, σ = {ratios[1] * factor:g} (Nyquist)",
              f"(d) 1/{factor}, σ = {ratios[2] * factor:g} (tuned)"]
    spectra = [log_spectrum(picture) for picture in (image, *small)]
    vmax = np.percentile(spectra[0], 99.9)
    figure, axes = plt.subplots(2, 4, figsize=(10.4, 5.4), layout="constrained")
    for column, picture in enumerate((image[window], *(s[small_window] for s in small))):
        show_grey(axes[0, column], picture, titles[column])
        extent = 0.5 if column == 0 else limit
        show_spectrum(axes[1, column], spectra[column], "", vmax, extent)
    axes[1, 0].add_patch(plt.Rectangle((-limit, -limit), 2 * limit, 2 * limit,
                                       fill=False, edgecolor=ORANGE, linewidth=1.5))
    axes[0, 0].set_ylabel("Close-up", color=INK)
    axes[1, 0].set_ylabel("log FFT magnitude", color=INK)
    figure.supxlabel("Spectrum axes: cycles / pixel of the original. Orange square: new Nyquist limit.",
                     fontsize=10, color=MUTED)
    figure.savefig(RESULTS_DIR / "report_figure.png", dpi=220)
    plt.close(figure)


def main():
    images = load_all()
    rows = table_by_image(images)
    summary = table_summary(rows)
    write_csv(RESULTS_DIR / "metrics_by_image.csv", rows)
    write_csv(RESULTS_DIR / "metrics_summary.csv", summary)
    write_csv(RESULTS_DIR / "metrics_summary_without_ruler.csv", table_summary(rows, skip=("ruler.512",)))
    write_csv(RESULTS_DIR / "ruler_grid_position.csv", table_grid_position(images["ruler.512"]))

    plot_sigma_curves()
    for stem in ("5.1.13", "4.2.03"):
        plot_spectra(images, stem)
    plot_moire(images, list(IMAGES))
    plot_report_figure(images)

    print(f"{'s':>2} {'method':8} {'PSNR (dB)':>9} {'SSIM':>7} {'aliasing %':>10}")
    for row in summary:
        print(f"{row['factor']:>2} {row['method']:8} {row['mean_psnr']:9.2f} "
              f"{row['mean_ssim']:7.4f} {row['mean_alias_percent']:10.2f}")


if __name__ == "__main__":
    main()
