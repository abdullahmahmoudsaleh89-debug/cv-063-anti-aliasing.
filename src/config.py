"""Settings shared by every script of project CV-063."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"
REPORT_DIR = ROOT / "report"

DATASET_URL = "https://sipi.usc.edu/database/misc.zip"
DATASET_PAGE = "https://sipi.usc.edu/database/database.php?volume=misc"

# Six images with fine patterns from the USC-SIPI miscellaneous volume.
# key = file stem in the archive, value = (short name, why it was chosen)
IMAGES = {
    "ruler.512": ("Ruler", "thin regular grid lines and tick marks"),
    "5.1.13": ("Resolution chart", "line groups of increasing frequency"),
    "4.2.03": ("Mandrill", "fur and whiskers"),
    "5.2.09": ("Aerial", "small roofs and streets"),
    "5.2.10": ("Stream and bridge", "leaves and branches"),
    "5.3.02": ("Airport", "runway markings and small structures"),
}

# Official "cksum" values published at https://sipi.usc.edu/database/checksums.php
CHECKSUMS = {
    "ruler.512": 3474880593,
    "5.1.13": 3183833270,
    "4.2.03": 3944512653,
    "5.2.09": 2449781192,
    "5.2.10": 1594033806,
    "5.3.02": 825310470,
}

# Down-sampling factors asked for in the brief.
FACTORS = (2, 4, 8)

# Nyquist rule used in this project: sigma = 0.5 * factor (derived in model.py).
NYQUIST_RATIO = 0.5

# Other values tested, as sigma / factor. 0 means "no pre-filter".
SIGMA_RATIOS = (0.0, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, 0.75, 1.00)
