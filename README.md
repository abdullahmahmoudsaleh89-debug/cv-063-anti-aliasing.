# CV-063 · Sampling, aliasing and anti-aliasing filters

- **Student:** Abdullah Mahmoud Saleh (عبد الله محمود صالح عويد الشمري), evening study
- **Course:** COM404 Computer Vision, Al-Farabi University, 2026–2027
- **Lecturer:** Dr. Almuntadher Mahmood
- **Lectures:** L1 (sampling, Nyquist, 2-D DFT) and L2 (Gaussian smoothing, convolution)

## Problem

Why do downsized photos show moiré patterns? This project measures how much aliasing appears when an image is
down-sampled by 2, 4 and 8, and how well a Gaussian pre-filter prevents it.

## Data

Six images with fine patterns from the [USC-SIPI miscellaneous volume](https://sipi.usc.edu/database/database.php?volume=misc).
See [data/README.md](data/README.md) for the list and the copyright notes.

```bash
python data/download_data.py
python src/prepare_data.py
```
