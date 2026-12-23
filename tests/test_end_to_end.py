"""Run every script in a temporary folder on a SYNTHETIC archive.

This checks that the scripts work together and reject bad input. Nothing here is
written to results/, and the numbers have no meaning for the report.
"""
import csv
import importlib.util
import io
import sys
import zipfile

import numpy as np
import pytest
from PIL import Image

from src import config, evaluate, prepare_data, train

spec = importlib.util.spec_from_file_location("download_data", config.ROOT / "data" / "download_data.py")
download_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(download_data)


def make_archive(path, stems):
    rng = np.random.default_rng(42)
    with zipfile.ZipFile(path, "w") as archive:
        for number, stem in enumerate(stems):
            y, x = np.mgrid[:128, :128]
            image = 128 + 70 * np.cos(0.012 * (number + 1) * (x ** 2 + y ** 2) / 4) + rng.normal(0, 8, (128, 128))
            image = np.clip(image, 0, 255).astype(np.uint8)
            if stem == "4.2.03":
                image = np.dstack([image] * 3)
            buffer = io.BytesIO()
            Image.fromarray(image).save(buffer, "TIFF")
            archive.writestr(f"misc/{stem}.tiff", buffer.getvalue())


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    raw, processed, results = tmp_path / "raw", tmp_path / "processed", tmp_path / "results"
    raw.mkdir()
    monkeypatch.setattr(download_data, "RAW_DIR", raw)
    monkeypatch.setattr(prepare_data, "RAW_DIR", raw)
    monkeypatch.setattr(prepare_data, "PROCESSED_DIR", processed)
    for module in (prepare_data, train, evaluate):
        monkeypatch.setattr(module, "RESULTS_DIR", results)
    return tmp_path


def test_cksum_matches_the_unix_program():
    assert download_data.cksum(b"123456789") == 930766865  # printf 123456789 | cksum
    assert download_data.cksum(b"") == 4294967295


def test_changed_image_is_rejected(workspace, monkeypatch):
    """The synthetic images are not the official ones, so the real check must fail."""
    archive = workspace / "misc.zip"
    make_archive(archive, config.IMAGES)
    monkeypatch.setattr(sys, "argv", ["download_data.py", "--zip", str(archive)])
    with pytest.raises(SystemExit, match="Checksum differs"):
        download_data.main()


def test_full_run(workspace, monkeypatch, capsys):
    archive = workspace / "misc.zip"
    make_archive(archive, config.IMAGES)
    with zipfile.ZipFile(archive) as content:
        monkeypatch.setattr(download_data, "CHECKSUMS", {
            stem: download_data.cksum(content.read(f"misc/{stem}.tiff")) for stem in config.IMAGES})
    monkeypatch.setattr(sys, "argv", ["download_data.py", "--zip", str(archive)])
    download_data.main()
    prepare_data.prepare()
    prepare_data.plot_samples()
    train.main()
    evaluate.main()

    results = workspace / "results"
    for name in ("dataset_summary.csv", "sample_images.png", "sigma_sweep.csv", "sigma_tuned.csv",
                 "metrics_by_image.csv", "metrics_summary.csv", "sigma_curves.png",
                 "metrics_summary_without_ruler.csv", "ruler_grid_position.csv",
                 "spectra_5.1.13.png", "moire_examples.png", "report_figure.png"):
        assert (results / name).stat().st_size > 0, name
    with open(results / "metrics_by_image.csv", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6 * 3 * 3
    assert all(float(row["sigma"]) == 0 for row in rows if row["method"] == "none")


def test_archive_with_missing_images_is_rejected(workspace, monkeypatch):
    archive = workspace / "misc.zip"
    make_archive(archive, ["ruler.512"])
    monkeypatch.setattr(sys, "argv", ["download_data.py", "--zip", str(archive)])
    with pytest.raises(SystemExit, match="not in"):
        download_data.main()


def test_broken_archive_is_rejected(workspace, monkeypatch):
    archive = workspace / "misc.zip"
    archive.write_text("this is not a zip file")
    monkeypatch.setattr(sys, "argv", ["download_data.py", "--zip", str(archive)])
    with pytest.raises(SystemExit, match="not a zip"):
        download_data.main()


def test_missing_data_gives_a_clear_message(workspace):
    with pytest.raises(SystemExit, match="download_data.py"):
        prepare_data.prepare()


def test_tuning_never_uses_the_held_out_image():
    """Make one image prefer a different sigma; its own tuned value must not follow it."""
    odd = "ruler.512"
    rows = [{"image": stem, "factor": factor, "sigma_over_s": ratio,
             "psnr": -100 * abs(ratio - (1.0 if stem == odd else 0.25))}
            for stem in config.IMAGES for factor in config.FACTORS for ratio in config.SIGMA_RATIOS]
    tuned = {(r["image"], r["factor"]): r["sigma_over_s"] for r in train.tune_leave_one_out(rows)}
    assert all(tuned[odd, factor] == 0.25 for factor in config.FACTORS)
