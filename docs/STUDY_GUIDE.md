# Study guide

## 1. Requirements and where they are met

| Requirement | Source | Where | Check |
| --- | --- | --- | --- |
| 6 USC-SIPI images with fine patterns | Brief CV-063 | `src/config.py`, `data/download_data.py` | `results/dataset_summary.csv` |
| Down-sample by 2, 4, 8 with and without a Gaussian | Brief, method 1 | `run_pipeline` in `src/model.py` | `test_decimation_folds_frequencies` |
| σ from the Nyquist rule, and other values | Brief, method 2 | `nyquist_sigma`, `src/train.py` | `results/sigma_sweep.csv` |
| Up-sample back and compare | Brief, method 3 | `upsample`, `src/evaluate.py` | `test_upsampling_keeps_samples_in_place` |
| PSNR and SSIM table | Brief, results | `src/metrics.py` | `results/metrics_summary.csv`, compared with scikit-image in the tests |
| FFT magnitude before and after | Brief, results | `src/features.py` | `results/spectra_*.png` |
| Visual examples of moiré | Brief, results | `plot_moire` in `src/evaluate.py` | `results/moire_examples.png` |
| Baseline kept for comparison, no leakage | Assignment, §1 and §4 | methods `none`, `nyquist`, `tuned` | `test_tuning_never_uses_the_held_out_image` |
| Two-page PDF, 11 pt, A4 | Assignment, §3 | `report/report.pdf` | not added yet |

## 2. Formulas

| Idea | Formula | Lecture |
| --- | --- | --- |
| Nyquist criterion | fs ≥ 2 fmax | L1, §1.2 |
| Folding | f appears at \|fs − f\| (for fs/2 < f < fs) | L1, Question 1.3 |
| 2-D DFT | I(u,v) = 1/(Ncols·Nrows) Σ I(x,y) exp(−i2π(xu/Ncols + yv/Nrows)) | L1, §1.6 |
| Convolution theorem | convolution in the image = multiplication in the DFT | L1, §1.6 |
| Gaussian smoothing | G_σ(x) ∝ exp(−x²/(2σ²)), separable | L2 |
| Gaussian gain | H(f) = exp(−2π²σ²f²) | added: the Fourier transform of G_σ |
| PSNR | 10 log10(255² / MSE) | added |
| SSIM | Wang et al., 2004 | added |

The lectures state the Nyquist criterion but give no formula for σ. The rule σ = s/2 is this project's choice, derived in
`nyquist_sigma`.

## 3. Worked example

An image has 512 pixels per row and stripes with 120 cycles. Keep every 4th pixel.

1. New sampling: 512 / 4 = 128 samples, so the limit is 128 / 2 = 64 cycles.
2. 120 > 64, so the stripes alias to 128 − 120 = 8 cycles: wide false stripes.
3. In cycles per pixel, f = 120/512 = 0.234. With σ = 4/2 = 2, H(f) = exp(−2π²·4·0.234²) = 0.013.
4. The false stripes keep about 1.3 % of their contrast.

`python src/demo_aliasing.py` prints steps 1 and 2 with measured values.

## 4. Questions to prepare for the demo

1. **What is aliasing?** A pattern finer than two pixels per period cannot be stored, so it appears as a coarser pattern
   that does not exist.
2. **Why filter before down-sampling and not after?** After sampling, the false pattern has the same frequency as real
   content, so no filter can separate them.
3. **Why a Gaussian and not an ideal low-pass filter?** The ideal filter cuts exactly at the limit but creates ringing
   near edges. The Gaussian has no ringing, but it leaves a little aliasing and blurs some real detail.
4. **Why σ = s/2?** See section 2 and `nyquist_sigma`: it removes 99.3 % of the amplitude at 1/s, the frequency that
   gives the widest moiré stripes.
5. **What happens if σ is too small or too large?** Too small leaves aliasing. Too large removes detail that the small
   image could have kept.
6. **Why does PSNR alone not measure aliasing?** Lost detail and false detail both lower PSNR. The aliasing share
   measures only the false part.
7. **Why is up-sampling written by hand?** Library resizing often assumes pixel centres shifted by half a pixel. Here
   small pixel k must return to position k·s, otherwise the shift lowers PSNR for the wrong reason.
8. **Why mirror the image before the DFT split?** The DFT repeats the image. Without mirroring, the jump between the left
   and right borders would be counted as fine detail.
