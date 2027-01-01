"""Checks for the combined v2 dataset: the build step (synthetic) and the committed manifest."""
import collections
import csv
import hashlib

import cv2
import numpy as np
import pytest

from training.build_combined import FIELDS, MANIFEST, build, capture_seconds


def test_capture_seconds_orders_photos():
    a, b = "IMG_20230412_181449_jpg", "IMG20230412181455_jpg"
    assert capture_seconds(b) - capture_seconds(a) == 6


def test_build_copies_only_kept_rows_and_never_overwrites(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    rows = []
    for i, status in enumerate(["keep", "near_duplicate"]):
        cv2.imwrite(str(src / f"{i}.png"), np.full((80, 80, 3), 40 * i, np.uint8))
        (src / f"{i}.txt").write_text("0 0.5 0.5 0.2 0.2\n")
        sha = hashlib.sha256((src / f"{i}.png").read_bytes()).hexdigest()
        rows.append(["s", f"{i}.png", sha, "g", status, "", "train" if status == "keep" else "", 1, 0])
    manifest = tmp_path / "m.csv"
    with open(manifest, "w", newline="") as f:
        csv.writer(f).writerows([FIELDS] + rows)
    info = build(manifest, tmp_path / "out", {"s": src})
    assert info["images"] == 1
    assert (tmp_path / "out" / "labels" / "train" / "s__0.txt").read_bytes() == (src / "0.txt").read_bytes()
    with pytest.raises(SystemExit):
        build(manifest, tmp_path / "out", {"s": src})


@pytest.mark.skipif(not MANIFEST.exists(), reason="v2 manifest not generated")
def test_manifest_has_no_leakage_or_repeated_files():
    with open(MANIFEST, newline="") as f:
        rows = list(csv.DictReader(f))
    splits = collections.defaultdict(set)
    for r in rows:
        if r["status"] == "keep":
            splits[r["scene"]].add(r["split"])
    assert all(len(s) == 1 and s <= {"train", "val", "test"} for s in splits.values())
    kept = [r["sha256"] for r in rows if r["status"] == "keep"]
    assert len(kept) == len(set(kept))
    assert {r["scene"] for r in rows if r["status"] != "keep"} <= set(splits)
