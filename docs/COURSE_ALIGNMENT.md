# Course alignment: CV-063

How each part of the project follows the COM404 material. "Notes" is `COM404 Computer Vision Course Notes.pdf` and "slides" is
`Lectures 1-4.pptx`.

## 1. Lecture 1: sampling, Nyquist and aliasing

*Notes §1.2, pp. 4–6; slide 8.*

A grid can only represent a pattern with at least two samples per period:

```math
f_s \ge 2 f_{max}
```

Keeping every $s$-th pixel lowers the sampling frequency from 1 to $1/s$ samples per pixel, so the highest representable
frequency falls from $1/2$ to $1/(2s)$ cycles per pixel. A frequency above the limit folds back, as in Question 1.3 (pp. 5–6):

```math
f_{seen} = |f_s - f|
```

There, 640 samples of 400 cycles look like 240 cycles. `test_course_question_1_3` repeats that example.

*Code:* `decimate` in `src/model.py`.

## 2. Lecture 1: the 2-D DFT

*Notes §1.6, pp. 12–14; slides 13–15.*

```math
I(u,v) = \frac{1}{N_{cols} N_{rows}} \sum_{x,y} I(x,y)\, e^{-i 2\pi \left(\frac{xu}{N_{cols}} + \frac{yv}{N_{rows}}\right)}
```

The centre value (DC) is the mean grey level. The project uses the DFT twice:

1. to show the spectra before and after down-sampling (`dft_magnitude` in `src/features.py`, same normalisation);
2. to split an image at the new Nyquist limit (`split_at_nyquist` in `src/model.py`).

Convolution in the image equals multiplication in the DFT (notes p. 13, slide 14). This is why a blur can be read as a
gain for each frequency.

## 3. Lecture 2: Gaussian smoothing and convolution

*Notes §2.3, p. 20; slides 22 and 23.*

The pre-filter is a convolution with $G_\sigma(x) \propto e^{-x^2/(2\sigma^2)}$. It is separable: one pass over the columns and
one over the rows. The cost argument on p. 22 applies: a 17 × 17 kernel (σ = 2) needs 289 multiplications per pixel
directly and 34 when separated.

*Code:* `gaussian_kernel` and `gaussian_blur` in `src/model.py`.

## 4. Combining them: σ from the Nyquist rule

This step is the project's own derivation. The lectures do not give a formula for σ.

The Fourier transform of the Gaussian gives the gain at each frequency:

```math
H(f) = e^{-2\pi^2 \sigma^2 f^2}
```

The most visible moiré comes from $f \approx 1/s$, because it folds to $|1/s - f| \approx 0$, a very wide false stripe. With
$\sigma = s/2$:

| Frequency | Gain | Meaning |
| --- | ---: | --- |
| $1/s$ | $e^{-\pi^2/2} = 0.007$ | the widest false stripes almost disappear |
| $1/(2s)$ | $e^{-\pi^2/8} = 0.29$ | real detail near the limit is also weakened |

Both values are the same for every $s$. The second one is the price of the rule, and it explains why a smaller σ gives a
better PSNR in the results.

*Code:* `nyquist_sigma` and `gaussian_response`, checked by `test_nyquist_sigma_gains` and
`test_measured_gain_matches_formula`.

## 5. Additional methods, not from Lectures 1 and 2

| Method | Why it is needed | Reference |
| --- | --- | --- |
| PSNR | asked for in the brief | $10\log_{10}(255^2/MSE)$ |
| SSIM | asked for in the brief | Wang et al. (2004) |
| Bicubic up-sampling | "up-sample back" in the brief | Keys (1981) |
| Aliasing share | separates false detail from lost detail | defined below |

**Aliasing share.** Let $J$ be the filtered image and $J = J_{low} + J_{high}$ its split at $1/(2s)$. Down-sampling
$\downarrow$ is linear, so

```math
\downarrow\!J \;=\; \downarrow\!J_{low} \;+\; \downarrow\!J_{high}
```

The last term cannot be represented on the small grid, so everything in it is aliasing:

```math
share = 100\;\frac{\lVert \downarrow\!J_{high} \rVert^2}{\lVert \downarrow\!J_{low} - mean \rVert^2 + \lVert \downarrow\!J_{high} \rVert^2}
```
