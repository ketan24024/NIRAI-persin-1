"""UNIT tests on SYNTHETIC fixtures: class-only label corrections."""
import csv

import cv2
import numpy as np
import pytest

from training.correct_labels import build, verify

HEAD = ["split", "file", "box_number", "old_class", "new_class", "x", "y", "w", "h", "reason", "certainty",
        "reviewer", "review_date"]
LABEL = b"0 0.5 0.5 0.2 0.2\n0 0.25 0.25 0.1 0.1"


def make(tmp_path, split="train", number="2", old="0", new="1", x="0.25"):
    src = tmp_path / "v"
    for i, s in enumerate(("train", "val", "test")):
        for kind in ("images", "labels"):
            (src / kind / s).mkdir(parents=True)
        cv2.imwrite(str(src / "images" / s / f"{s}.png"), np.full((80, 80, 3), i * 60, np.uint8))
        (src / "labels" / s / f"{s}.txt").write_bytes(LABEL)
    (src / "dataset_info.json").write_text('{"dataset_version": "x"}')
    (src / "data.yaml").write_text("path: data/processed/v\n")
    with open(tmp_path / "c.csv", "w", newline="") as f:
        csv.writer(f).writerows([HEAD, [split, f"{split}.png", number, old, new, x, "0.25", "0.1", "0.1",
                                        "why", "provisional", "me", "today"]])
    return src, tmp_path / "out", tmp_path / "c.csv", tmp_path / "versions"


def test_only_the_class_digit_changes(tmp_path):
    src, out, cor, ver = make(tmp_path)
    build(src, out, cor, ver)
    assert (out / "labels" / "train" / "train.txt").read_bytes() == b"0 0.5 0.5 0.2 0.2\n1 0.25 0.25 0.1 0.1"
    assert (src / "labels" / "train" / "train.txt").read_bytes() == LABEL
    checks = verify(src, out, cor, ver)
    assert all(checks.values()), checks
    with pytest.raises(SystemExit):
        build(src, out, cor, ver)


@pytest.mark.parametrize("bad", [{"split": "test"}, {"number": "3"}, {"number": "0"}, {"old": "1"},
                                 {"new": "0"}, {"new": "2"}, {"x": "0.250"}])
def test_mismatch_writes_nothing(tmp_path, bad):
    src, out, cor, ver = make(tmp_path, **bad)
    with pytest.raises(SystemExit):
        build(src, out, cor, ver)
    assert not out.exists() and not ver.exists()
