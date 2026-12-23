# Implementation plan and design: CV-063

## 1. Data flow

```text
misc.zip (USC-SIPI)
  │  data/download_data.py    extract 6 images, compare with the official checksums
  ▼
data/raw/*.tiff
  │  src/prepare_data.py      8-bit grey, size check, variance above each Nyquist limit
  ▼
data/processed/*.png
  │  src/train.py             6 images × 3 factors × 11 values of σ/s
  ▼
results/sigma_sweep.csv, sigma_tuned.csv
  │  src/evaluate.py          baseline, Nyquist σ, tuned σ; tables and figures
  ▼
results/metrics_*.csv, *.png
  │  src/generate_report.py   reads the tables, stops if there are more than 2 pages
  ▼
report/report.pdf
```

## 2. One setting, step by step

```text
I ──► Gaussian (σ) ──► J ──► keep every s-th pixel ──► bicubic up-sampling ──► PSNR, SSIM against I
                       │
                       └──► DFT split at 1/(2s) ──► down-sample both parts ──► aliasing share
```

## 3. Design decisions

1. **Own code for the core steps.** The Gaussian kernel, decimation, interpolation, PSNR and SSIM are written from their
   definitions, so each one can be explained. SciPy only runs the 1-D convolutions. The tests compare PSNR and SSIM with
   scikit-image.
2. **Aligned up-sampling.** Many libraries place pixel centres half a pixel apart from `image[::s]`. That shift would
   lower PSNR for a reason that has nothing to do with aliasing. Here small pixel k returns exactly to position k·s.
3. **Mirrored DFT split.** The DFT repeats the image, so a difference between opposite borders looks like fine detail. The
   image is mirrored first, which is also the border rule of the Gaussian filter.
4. **Exact input.** The six files are compared with the checksums published by USC-SIPI, so a different image cannot
   change the results unnoticed.
5. **Report from tables.** The report has no typed-in results. Its numbers come from `results/*.csv`.

## 4. Milestones and acceptance checks

| Milestone | Accepted when |
| --- | --- |
| Data | all six checksums match the official list |
| Core pipeline | folding matches Question 1.3 of the notes, and the measured Gaussian gain matches its formula |
| σ study | 198 rows in `sigma_sweep.csv`; tuning never uses the held-out image |
| Evaluation | 54 rows in `metrics_by_image.csv`; spectra and moiré figures written |
| Report | two A4 pages, 11 pt, six sections |
| Reproduction | a fresh clone gives the same CSV files |
