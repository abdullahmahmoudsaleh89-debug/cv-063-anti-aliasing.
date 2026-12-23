# Project specification: CV-063

## 1. Identification

| Item | Value | Source |
| --- | --- | --- |
| Student | Abdullah Mahmoud Saleh (عبد الله محمود صالح عويد الشمري) | Projects document, p. 7, evening list, no. 20 |
| Study | Evening (الدراسة المسائية) | Projects document, pp. 7 and 28 |
| Project | CV-063, Sampling, aliasing and anti-aliasing filters | Projects document, pp. 7 and 28 |
| Topic | Image formation, Lectures 1 and 2 | Projects document, p. 28 |
| Course | COM404 Computer Vision, fourth stage, 2026–2027 | Projects document, p. 1 |
| Lecturer | Dr. Almuntadher Mahmood | Projects document, p. 1 |

"Projects document" is `COM404 Projects_2026-2027.pdf`.

## 2. What the brief asks for (p. 28)

- **Problem:** explain why downsized photos show moiré, measure the aliasing, and measure how filtering prevents it.
- **Data:** six images with fine patterns from the USC-SIPI miscellaneous volume.
- **Method:**
  1. Down-sample by 2, 4 and 8, with and without a Gaussian pre-filter.
  2. Choose σ from the Nyquist rule and test other values.
  3. Up-sample back and compare.
- **Results:** a PSNR and SSIM table, FFT magnitude before and after, and visual examples of moiré.

## 3. What every project must deliver (pp. 2–4)

- A public repository with runnable code, `requirements.txt`, a data download script and no dataset files.
- A README with the problem, data, commands, main table, one figure and a link to the report.
- `report/report.pdf`: A4, 11 pt, two pages at most, with six fixed sections and no introduction.
- A baseline comparison, no data leakage, reproducible numbers, and citations that include AI assistance.

## 4. Choices the brief leaves open

| Question | Choice | Reason |
| --- | --- | --- |
| Which six images? | Two test charts (ruler, resolution chart) and four photographs (mandrill, aerial, stream and bridge, airport) | The charts have known patterns; the photographs show the effect on real texture |
| Colour or grey? | 8-bit grey | One channel is enough to show aliasing; five of the six images are already grey |
| Which "Nyquist rule" for σ? | σ = s/2 | The lectures give the Nyquist criterion but no formula for σ. The derivation is in [COURSE_ALIGNMENT.md](COURSE_ALIGNMENT.md) |
| Which other values of σ? | σ/s = 0 and ten values from 0.15 to 1.00 | Covers "too little" to "too much" smoothing around s/2 |
| Which interpolation? | Bicubic (Keys, a = −0.5) | Smooth result, and it returns every kept pixel to its original position |
| How to measure aliasing itself? | Aliasing share | PSNR and SSIM mix false detail with lost detail; the share measures only false detail |

## 5. Evaluation protocol

- **Compared settings:** no filter (baseline), Nyquist σ, and tuned σ, for each of the 6 images and 3 factors (18 cases).
- **Tuning:** for each image, σ is the value with the best mean PSNR on the other five images (leave-one-image-out).
- **Reference:** the original grey image. Restored images are clipped to 0–255 before PSNR and SSIM.
- **Synthetic images** are used only in the tests and in `src/demo_aliasing.py`, never in the results table.
