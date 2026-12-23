"""Get the six USC-SIPI images used in this project.

    python data/download_data.py                  download misc.zip (about 12 MB)
    python data/download_data.py --zip misc.zip   use an archive you already have

Only the six images listed in src/config.py are extracted, into data/raw/.
"""
import argparse
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import DATASET_PAGE, DATASET_URL, IMAGES, RAW_DIR  # noqa: E402

IMAGE_SUFFIXES = {".tiff", ".tif"}


def download(url, target):
    """Download to a temporary name first, so a broken download is never used."""
    partial = target.with_suffix(".part")
    request = urllib.request.Request(url, headers={"User-Agent": "cv-063-student-project"})
    with urllib.request.urlopen(request, timeout=60) as response, open(partial, "wb") as out:
        shutil.copyfileobj(response, out)
    partial.replace(target)


def extract_selected(archive_path, out_dir):
    """Extract the selected images and return {stem: path}."""
    found = {}
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.namelist():
            name = PurePosixPath(member).name
            suffix = PurePosixPath(name).suffix.lower()
            stem = name[: -len(suffix)] if suffix else name
            if suffix in IMAGE_SUFFIXES and stem in IMAGES:
                target = out_dir / f"{stem}.tiff"
                with archive.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                found[stem] = target
    missing = sorted(set(IMAGES) - set(found))
    if missing:
        raise SystemExit(f"These images are not in {archive_path}: {', '.join(missing)}")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zip", type=Path, help="path to a misc.zip you already downloaded")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    archive = args.zip
    if archive is None:
        archive = RAW_DIR / "misc.zip"
        if not archive.exists():
            print(f"Downloading {DATASET_URL}")
            try:
                download(DATASET_URL, archive)
            except OSError as error:
                raise SystemExit(
                    f"Download failed: {error}\n"
                    f"Download misc.zip by hand from {DATASET_PAGE}\n"
                    "then run: python data/download_data.py --zip path/to/misc.zip"
                )
    if not zipfile.is_zipfile(archive):
        raise SystemExit(f"{archive} is not a zip archive")

    for stem, path in sorted(extract_selected(archive, RAW_DIR).items()):
        print(f"{stem:10s} {IMAGES[stem][0]:18s} {path.stat().st_size:>9,d} bytes")


if __name__ == "__main__":
    main()
