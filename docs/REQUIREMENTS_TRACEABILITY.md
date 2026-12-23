# Requirements traceability: CV-063

This matrix covers the technical requirements: code, experiments and report. "Projects" is `COM404 Projects_2026-2027.pdf`.

| ID | Requirement | Source | Implementation | Evidence |
| --- | --- | --- | --- | --- |
| R1 | Correct student and project | Projects pp. 7, 28 | `README.md`, report header | Name and code match row 20 of the evening list |
| R2 | Six USC-SIPI images with fine patterns | Projects p. 28 | `src/config.py`, `data/download_data.py` | Six official checksums match; `results/dataset_summary.csv` |
| R3 | Down-sample by 2, 4, 8 without a filter | Projects p. 28, method 1 | `decimate` | `test_decimation_folds_frequencies` |
| R4 | The same with a Gaussian pre-filter | Projects p. 28, method 1 | `gaussian_blur` | `test_measured_gain_matches_formula` |
| R5 | σ from the Nyquist rule | Projects p. 28, method 2 | `nyquist_sigma` | `test_nyquist_sigma_gains`; derivation in `COURSE_ALIGNMENT.md` |
| R6 | Test other values of σ | Projects p. 28, method 2 | `src/train.py` | `results/sigma_sweep.csv`, `results/sigma_curves.png` |
| R7 | Up-sample back and compare | Projects p. 28, method 3 | `upsample` | `test_upsampling_keeps_samples_in_place` |
| R8 | PSNR and SSIM table | Projects p. 28, results | `src/metrics.py`, `src/evaluate.py` | `results/metrics_summary.csv`; `test_metrics_match_scikit_image` |
| R9 | FFT magnitude before and after | Projects p. 28, results | `src/features.py`, `plot_spectra` | `results/spectra_5.1.13.png`, `results/spectra_4.2.03.png` |
| R10 | Visual examples of moiré | Projects p. 28, results | `plot_moire` | `results/moire_examples.png`, `results/report_figure.png` |
| R11 | Baseline comparison without leakage | Projects p. 4 | methods `none`, `nyquist`, `tuned` | `test_tuning_never_uses_the_held_out_image` |
| R12 | Repository structure, no dataset files | Projects p. 3 | folders, `.gitignore` | `data/raw/` and `data/processed/` are ignored by git |
| R13 | README content | Projects p. 3 | `README.md` | Problem, data, commands, table, figure, report link |
| R14 | Two-page A4 report, 11 pt, six sections | Projects p. 3 | `src/generate_report.py` | The script stops if there are more than two pages |
| R15 | Reproducible numbers | Projects pp. 3–4 | no random numbers in the pipeline | A fresh clone gives identical CSV files |
| R16 | Cite the dataset, code and AI assistance | Projects pp. 3–4 | `README.md`, report | "Citations and AI assistance" section, "Sources" line |
