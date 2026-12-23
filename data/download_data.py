"""Get the six USC-SIPI images used in this project.

    python data/download_data.py                  download misc.zip (about 11 MB)
    python data/download_data.py --zip misc.zip   use an archive you already have

Only the six images listed in src/config.py are extracted, into data/raw/.
Each one is compared with the checksum published by USC-SIPI.
"""
import argparse
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import CHECKSUMS, DATASET_PAGE, DATASET_URL, IMAGES, RAW_DIR  # noqa: E402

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


def cksum(data):
    """Checksum of the Unix "cksum" program (CRC-32, polynomial 0x04C11DB7).

    The file length is added after the data, lowest byte first, and the result
    is inverted. Python's zlib.crc32 uses another bit order, so it differs.
    """
    table = []
    for byte in range(256):
        value = byte << 24
        for _ in range(8):
            value = ((value << 1) ^ 0x04C11DB7 if value & 0x80000000 else value << 1) & 0xFFFFFFFF
        table.append(value)
    length, tail = len(data), bytearray()
    while length:
        tail.append(length & 0xFF)
        length >>= 8
    crc = 0
    for byte in data + bytes(tail):
        crc = ((crc << 8) & 0xFFFFFFFF) ^ table[(crc >> 24) ^ byte]
    return crc ^ 0xFFFFFFFF


def verify(paths):
    """Stop if a file is not identical to the one published by USC-SIPI."""
    wrong = [stem for stem, path in paths.items() if cksum(path.read_bytes()) != CHECKSUMS[stem]]
    if wrong:
        raise SystemExit(f"Checksum differs from the official list: {', '.join(sorted(wrong))}. "
                         "Delete data/raw/ and download the archive again.")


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

    images = extract_selected(archive, RAW_DIR)
    verify(images)
    for stem, path in sorted(images.items()):
        print(f"{stem:10s} {IMAGES[stem][0]:18s} {path.stat().st_size:>9,d} bytes  checksum OK")


if __name__ == "__main__":
    main()
