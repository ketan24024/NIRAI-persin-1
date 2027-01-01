"""UNIT tests on SYNTHETIC fixtures: applying review decisions to make a new dataset version."""
import csv

import cv2
import numpy as np
import pytest

from training.curate_reviewed import build, sha, verify

HEAD = ["split", "source", "file", "decision", "reason", "reviewer", "review_date"]


def make(tmp_path, decisions):
    src = tmp_path / "v"
    man = [["source", "file", "sha256", "scene", "status", "duplicate_of"]]
    for i, (split, name) in enumerate([("train", "a"), ("train", "b"), ("val", "c"), ("val", "d"), ("test", "e")]):
        for kind in ("images", "labels"):
            (src / kind / split).mkdir(parents=True, exist_ok=True)
        img = src / "images" / split / f"s__{name}.png"
        cv2.imwrite(str(img), np.full((80, 80, 3), i * 40, np.uint8))
        (src / "labels" / split / f"s__{name}.txt").write_text("0 0.5 0.5 0.2 0.2\n")
        man.append(["s", f"{name}.png", sha(img), f"sc{i}", "keep", ""])
    (src / "dataset_info.json").write_text('{"dataset_version": "x"}')
    for path, rows in ((tmp_path / "m.csv", man),
                       (tmp_path / "r.csv", [HEAD] + [[s, "s", f, d, "why", "me", "today"] for s, f, d in decisions])):
        with open(path, "w", newline="") as f:
            csv.writer(f).writerows(rows)
    return src, tmp_path / "out", tmp_path / "r.csv", tmp_path / "versions", tmp_path / "m.csv"


def test_excludes_from_train_and_val_only(tmp_path):
    src, out, review, ver, man = make(tmp_path, [("train", "a.png", "exclude"), ("val", "c.png", "exclude")])
    info = build(src, out, review, ver)
    assert info["per_split"] == {"train": 1, "val": 1, "test": 1}
    checks, _ = verify(src, out, review, ver, man)
    assert all(checks.values()), checks
    assert (src / "images" / "train" / "s__a.png").exists()
    with pytest.raises(SystemExit):
        build(src, out, review, ver)
    (out / "labels" / "test" / "s__e.txt").write_text("1 0.5 0.5 0.2 0.2\n")
    checks, _ = verify(src, out, review, ver, man)
    assert not checks["test_split_identical"] and not checks["checksums_match"]


@pytest.mark.parametrize("row", [("test", "e.png", "exclude"), ("train", "a.png", "relabel"),
                                 ("train", "a.png", ""), ("val", "a.png", "exclude")])
def test_unsafe_decisions_write_nothing(tmp_path, row):
    src, out, review, ver, _ = make(tmp_path, [row])
    with pytest.raises(SystemExit):
        build(src, out, review, ver)
    assert not out.exists() and not ver.exists()


def test_additional_review_file_is_merged_and_repeats_are_refused(tmp_path):
    src, out, review, ver, man = make(tmp_path, [("train", "a.png", "exclude")])
    extra = tmp_path / "extra.csv"
    with open(extra, "w", newline="") as f:
        csv.writer(f).writerows([HEAD, ["val", "s", "c.png", "exclude", "copy", "me", "today"]])
    assert build(src, out, [review, extra], ver)["per_split"] == {"train": 1, "val": 1, "test": 1}
    assert all(verify(src, out, [review, extra], ver, man)[0].values())
    with pytest.raises(SystemExit):
        build(src, tmp_path / "again", [review, review], ver)
