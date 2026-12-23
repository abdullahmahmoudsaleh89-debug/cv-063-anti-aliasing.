# Study guide

Use this file to prepare the 5-minute demo. The theory with page references is in
[COURSE_ALIGNMENT.md](COURSE_ALIGNMENT.md).

## 0. Demo in five minutes

1. `python src/demo_aliasing.py`: folding measured against the formula, and the ring image (`results/synthetic_zone_plate.png`).
2. `python src/evaluate.py`: the final table on the real images.
3. Open `results/report_figure.png`: three bars become one or two false bars without the filter.
4. Open `results/sigma_curves.png`: more smoothing lowers aliasing, but PSNR peaks near 0.3s.

## 1. Worked example

An image has 512 pixels per row and stripes with 120 cycles. Keep every 4th pixel.

1. New sampling: 512 / 4 = 128 samples, so the limit is 128 / 2 = 64 cycles.
2. 120 > 64, so the stripes alias to 128 − 120 = 8 cycles: wide false stripes.
3. In cycles per pixel, f = 120/512 = 0.234. With σ = 4/2 = 2, H(f) = exp(−2π²·4·0.234²) = 0.013.
4. The false stripes keep about 1.3 % of their contrast.

`python src/demo_aliasing.py` prints steps 1 and 2 with measured values.

## 2. Questions about the method

1. **What is aliasing?** A pattern finer than two pixels per period cannot be stored, so it appears as a coarser pattern
   that does not exist.
2. **Why filter before down-sampling and not after?** After sampling, the false pattern has the same frequency as real
   content, so no filter can separate them.
3. **Why a Gaussian and not an ideal low-pass filter?** The ideal filter cuts exactly at the limit but creates ringing
   near edges. The Gaussian has no ringing, but it leaves a little aliasing and blurs some real detail.
4. **Why σ = s/2?** See [COURSE_ALIGNMENT.md](COURSE_ALIGNMENT.md), section 4: it removes 99.3 % of the amplitude at 1/s, the frequency that
   gives the widest moiré stripes.
5. **What happens if σ is too small or too large?** Too small leaves aliasing. Too large removes detail that the small
   image could have kept.
6. **Why does PSNR alone not measure aliasing?** Lost detail and false detail both lower PSNR. The aliasing share
   measures only the false part.
7. **Why is up-sampling written by hand?** Library resizing often assumes pixel centres shifted by half a pixel. Here
   small pixel k must return to position k·s, otherwise the shift lowers PSNR for the wrong reason.
8. **Why mirror the image before the DFT split?** The DFT repeats the image. Without mirroring, the jump between the left
   and right borders would be counted as fine detail.

## 3. Questions about the results

1. **Did the Nyquist σ win?** It gives the least aliasing for every s (for example 30.3 % to 2.6 % at s = 4). It does not
   give the best PSNR or SSIM, because it also weakens real detail below the limit (gain 0.29 at the limit).
2. **Which σ would you use?** σ = s/2 when moiré must not show. About 0.3s when the picture must stay close to the
   original.
3. **Why is PSNR lower with the Nyquist σ at s = 2 (22.37 against 22.66 dB)?** Little content aliases at s = 2, so the
   filter loses more real detail than the false detail it removes.
4. **Why does the ruler get so dark at s = 8 without a filter?** Its lines are at pixels 0, 16, 32, ... and sampling keeps
   0, 8, 16, ..., so every line is kept while most of the white between them is dropped. The mean falls from 227 to 88.
   Starting at pixel 1 misses the grid lines, and the mean becomes 253.
5. **Why does the ruler still show 44 % aliasing at s = 8 with the filter?** The line spacing is 16 pixels, so its frequency
   is 1/16, exactly the new limit 1/(2·8). The Gaussian only reduces it to 0.29.
6. **How was σ tuned without cheating?** For each image, σ is the value with the best mean PSNR on the other five images.
7. **How do you know the code is right?** The tests check frequency folding against Question 1.3 of the notes, the Gaussian
   gain against its formula, and PSNR and SSIM against scikit-image.
