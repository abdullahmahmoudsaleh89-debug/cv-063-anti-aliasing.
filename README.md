# CV-063 · Sampling, aliasing and anti-aliasing filters

[![Two-page report (PDF)](report/assets/report-button.svg)](report/report.pdf)

- **Student:** Abdullah Mahmoud Saleh (عبد الله محمود صالح عويد الشمري), evening study
- **Course:** COM404 Computer Vision, Al-Farabi University, 2026–2027
- **Lecturer:** Dr. Almuntadher Mahmood
- **Lectures:** L1 (sampling, Nyquist, 2-D DFT) and L2 (Gaussian smoothing, convolution)
- **Project code:** CV-063 (Image formation)
- **Report:** [report/report.pdf](report/report.pdf) (2 pages)

## Problem

Why do downsized photos show moiré patterns? This project measures how much aliasing appears when an image is
down-sampled by 2, 4 and 8, and how well a Gaussian pre-filter prevents it. Success means a lower aliasing share than
plain down-sampling, without a lower PSNR or SSIM after up-sampling back.

**Main result:** at s = 4 without a filter, 30.3 % of the small image's energy is aliasing (mean of six images). A Gaussian
with σ = s/2 lowers it to 2.6 % and raises PSNR by 1.3 dB, but SSIM falls from 0.543 to 0.498 because real detail is blurred.

## Data

- **Dataset:** [USC-SIPI Image Database, miscellaneous volume](https://sipi.usc.edu/database/database.php?volume=misc), a zip of about 11 MB
- **Used here:** six images with fine patterns: ruler, resolution chart, mandrill, aerial, stream and bridge, airport
- **Integrity:** every file is compared with the checksum published by USC-SIPI
- **Pre-processing:** conversion to 8-bit grey
- **Split:** nothing is trained. When σ is tuned, the value for each image is chosen on the other five images
  (leave-one-image-out), so no image is used to tune its own result.

The file list and copyright notes are in [data/README.md](data/README.md).

## How to run

Tested with Python 3.13.

```bash
git clone https://github.com/abdullahmahmoudsaleh89-debug/cv-063-anti-aliasing. cv-063
cd cv-063
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt

python data/download_data.py       # download the six images and check them
python src/prepare_data.py         # grey conversion, dataset table
python src/train.py                # sigma study, about half a minute
python src/evaluate.py             # final table and figures
python src/generate_report.py      # report/report.pdf
```

If the download is blocked, get `misc.zip` from the dataset page and run
`python data/download_data.py --zip path/to/misc.zip`.

Two commands need no dataset:

```bash
python src/demo_aliasing.py        # aliasing on a synthetic pattern
python -m pytest -q                # tests
```

The pipeline uses no random numbers, so repeated runs give the same table.

## Method

1. Convert the image to grey, I.
2. Pre-filter: J = G_σ * I, with a separable Gaussian. σ = 0 is the baseline without a filter.
3. Down-sample: keep every s-th pixel, s = 2, 4, 8.
4. Up-sample back to the original size with bicubic interpolation on the same pixel grid.
5. Compare with I using PSNR and SSIM.
6. Measure aliasing directly: split J with the DFT at the new Nyquist limit 1/(2s). The part above the limit, after
   down-sampling, is the aliasing. The **aliasing share** is its energy as a percentage of the small image's energy.

**σ from the Nyquist rule.** Nyquist requires fs ≥ 2 fmax. Keeping every s-th pixel lowers the limit to 1/(2s), and a
frequency f above it folds to |1/s − f|. The most visible moiré comes from f ≈ 1/s, which folds to almost zero and looks
like a wide false stripe. The Gaussian gain is H(f) = exp(−2π²σ²f²). With **σ = s/2** the gain is 0.007 at 1/s and 0.29 at
1/(2s), for every s. `src/train.py` also tests σ/s from 0 to 1.

## Results

Mean over the six images. The best value for each s is in bold.

| s | Method | σ | PSNR (dB) | SSIM | Aliasing share (%) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2 | No filter (baseline) | – | 22.66 | 0.799 | 14.7 |
| 2 | Nyquist σ = s/2 | 1 | 22.37 | 0.729 | **1.1** |
| 2 | Tuned σ (leave-one-image-out) | 0.6 | **23.52** | **0.803** | 6.1 |
| 4 | No filter (baseline) | – | 18.03 | 0.543 | 30.3 |
| 4 | Nyquist σ = s/2 | 2 | 19.29 | 0.498 | **2.6** |
| 4 | Tuned σ (leave-one-image-out) | 1 or 1.2 | **19.89** | **0.562** | 12.0 |
| 8 | No filter (baseline) | – | 15.12 | 0.364 | 46.0 |
| 8 | Nyquist σ = s/2 | 4 | 17.45 | 0.369 | **8.0** |
| 8 | Tuned σ (leave-one-image-out) | 2.4 | **17.76** | **0.385** | 17.6 |

![Resolution chart and its spectra before and after down-sampling](results/report_figure.png)

*Resolution chart at s = 4. Without a filter (b), groups of three bars turn into one or two false bars. The Gaussian (c, d)
removes most of the false bars, but the fine detail becomes grey.*

- **The Nyquist σ = s/2 prevents aliasing best**, but it also blurs real detail. At s = 2 its PSNR is lower than with no
  filter, and SSIM fell in 16 of 18 cases.
- **The tuned σ, about 0.3s, has the highest PSNR and SSIM in the table.** It raised PSNR in all 18 cases but leaves more
  aliasing. In the full sweep, mean PSNR peaks at 0.30s and mean SSIM at 0.20s to 0.25s.
- **The ruler is an extreme case.** Its lines sit exactly on the sampling grid, so the result without a filter depends on
  the first pixel kept ([ruler_grid_position.csv](results/ruler_grid_position.csv)). Means without the ruler are in
  [metrics_summary_without_ruler.csv](results/metrics_summary_without_ruler.csv); the order of the methods is the same,
  except for SSIM at s = 8.

More outputs: [per-image table](results/metrics_by_image.csv), [all σ values](results/sigma_curves.png),
[moiré close-ups for all six images](results/moire_examples.png), spectra of the
[chart](results/spectra_5.1.13.png) and the [mandrill](results/spectra_4.2.03.png).

## Limitations

- Six images are few, and the ruler has a strong effect on the means.
- The images are processed in grey only.
- The Gaussian has no sharp cut-off: it lets some aliasing through and blurs some real detail. A windowed-sinc (Lanczos)
  filter is the next step.

## Theory check on a synthetic pattern

![Synthetic rings before and after down-sampling](results/synthetic_zone_plate.png)

The rings get finer towards the border. Keeping every 4th pixel creates false ring centres that are not in the original.
With the Gaussian (σ = 2) they almost disappear. This image is generated by code and is not one of the six test images.

## Project structure

```text
├── data/
│   ├── download_data.py       download, extract and check the six images
│   └── README.md              image list, checksums, copyright notes
├── src/
│   ├── config.py              image list, checksums, factors, sigma values
│   ├── prepare_data.py        grey conversion and dataset table
│   ├── model.py               Gaussian filter, down-sampling, up-sampling, aliasing share
│   ├── metrics.py             PSNR and SSIM
│   ├── features.py            FFT magnitude spectra
│   ├── train.py               sigma study (no learning, only parameter selection)
│   ├── evaluate.py            final tables and figures
│   ├── generate_report.py     two-page PDF report
│   ├── plotting.py            shared figure style
│   └── demo_aliasing.py       synthetic demo
├── tests/                     mathematical and end-to-end tests
├── docs/
│   ├── PROJECT_SPEC.md                requirements and open choices
│   ├── COURSE_ALIGNMENT.md            formulas with lecture pages
│   ├── IMPLEMENTATION_PLAN.md         data flow and design decisions
│   ├── REQUIREMENTS_TRACEABILITY.md   requirement → code → evidence
│   └── STUDY_GUIDE.md                 demo steps and questions
├── results/                   tables (CSV) and figures (PNG)
└── report/report.pdf
```

## Course alignment

| Lecture | Idea | Where |
| --- | --- | --- |
| L1, §1.2 | Nyquist criterion fs ≥ 2 fmax; a frequency f folds to \|fs − f\| | `decimate`, tested with Question 1.3 of the notes |
| L1, §1.6 | 2-D DFT and the convolution theorem | `src/features.py`, `split_at_nyquist` |
| L2, §2.3 | Convolution, separable Gaussian smoothing | `gaussian_blur` |

PSNR, SSIM, bicubic interpolation and the aliasing share are additions to the lectures. Details and derivations are in
[docs/COURSE_ALIGNMENT.md](docs/COURSE_ALIGNMENT.md).

## Citations and AI assistance

- USC-SIPI Image Database, University of Southern California, <https://sipi.usc.edu/database/>
- Wang, Z., Bovik, A. C., Sheikh, H. R., & Simoncelli, E. P. (2004). Image quality assessment: from error visibility to
  structural similarity. *IEEE Transactions on Image Processing*, 13(4), 600–612.
- Keys, R. (1981). Cubic convolution interpolation for digital image processing. *IEEE Transactions on Acoustics, Speech,
  and Signal Processing*, 29(6), 1153–1160.
- COM404 Computer Vision course notes, Lectures 1 and 2.
- Libraries: NumPy, SciPy, Pillow, Matplotlib, ReportLab. scikit-image and pytest are used only for tests.
- **AI assistance:** Claude (Anthropic) wrote the code, tests, documentation and report in this repository, following the CV-063
  brief.
