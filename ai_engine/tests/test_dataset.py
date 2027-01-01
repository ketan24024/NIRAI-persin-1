"""UNIT tests on SYNTHETIC fixtures: validation, class mapping, dedup, splitting."""
import csv
import shutil

import cv2
import numpy as np
import pytest

from training.common import parse_label, synthetic_dataset
from training.prepare_dataset import build, split_groups
from training.validate_dataset import validate, validate_image


def textured(seed, size=384):
    rng = np.random.default_rng(seed)
    im = np.zeros((size, size, 3), np.uint8)
    for _ in range(120):
        c = tuple(int(v) for v in rng.integers(0, 255, 3))
        x, y = (int(v) for v in rng.integers(0, size, 2))
        cv2.rectangle(im, (x, y), (x + int(rng.integers(5, 40)), y + int(rng.integers(5, 40))), c, -1)
    return im


def test_corrupt_images(tmp_path):
    (tmp_path / "empty.jpg").write_bytes(b"")
    (tmp_path / "junk.png").write_bytes(b"not an image")
    ok, buf = cv2.imencode(".jpg", textured(1))
    (tmp_path / "cut.jpg").write_bytes(buf.tobytes()[:len(buf) // 2])
    cv2.imwrite(str(tmp_path / "tiny.png"), np.zeros((8, 8, 3), np.uint8))
    for name in ("empty.jpg", "junk.png", "cut.jpg", "tiny.png"):
        assert validate_image(tmp_path / name)[1], name


@pytest.mark.parametrize("line", ["0 0.5 0.5 0.2", "2 0.5 0.5 0.2 0.2", "0 0.5 0.5 0 0.2", "0 0.95 0.5 0.3 0.2",
                                  "crop 0.5 0.5 0.2 0.2", "0 nan 0.5 0.2 0.2"])
def test_bad_annotations(tmp_path, line):
    f = tmp_path / "a.txt"
    f.write_text(line)
    rows, errors = parse_label(f, 2)
    assert not rows and errors


def test_validate_reports_missing_label_and_duplicate(tmp_path):
    synthetic_dataset(tmp_path, n=3)
    shutil.copy(tmp_path / "synthetic_000.png", tmp_path / "copy.png")
    r = validate(tmp_path, 2)
    assert r["missing_labels"] == ["copy.png"] and len(r["exact_duplicates"]) == 1


def test_split_is_reproducible_and_disjoint():
    groups = {i: [i % 2] for i in range(200)}
    a = split_groups(groups, seed=1)
    assert a == split_groups(groups, seed=1) and a != split_groups(groups, seed=2)
    assert set(a) == set(groups)
    assert [list(a.values()).count(s) for s in ("train", "val", "test")] == [140, 30, 30]


def make_raw(folder, n=12):
    folder.mkdir()
    for i in range(n):
        base = textured(i)
        variants = [base, cv2.flip(base, 1),
                    cv2.warpAffine(base, cv2.getRotationMatrix2D((192, 192), 25, 1.0), (384, 384))]
        for k, im in enumerate(variants):
            cv2.imwrite(str(folder / f"img{i:02d}_{k}.png"), im)
            (folder / f"img{i:02d}_{k}.txt").write_text(f"{i % 2} 0.5 0.5 0.3 0.3\n")
    return folder


def rows(out):
    with open(out / "manifest.csv") as f:
        return list(csv.DictReader(f))


def test_augmented_copies_never_cross_splits(tmp_path):
    raw = make_raw(tmp_path / "raw")
    build([("team_photos", raw)], tmp_path / "out", data_yaml=tmp_path / "data.yaml", log=None)
    where = {}
    for r in rows(tmp_path / "out"):
        where.setdefault(r["file"].split("_")[0], set()).add(r["split"].split("-")[0])
    assert all(len(s) == 1 for s in where.values()), where


def test_sessions_stay_together_and_output_is_not_overwritten(tmp_path):
    raw = make_raw(tmp_path / "raw")
    with open(raw / "groups.csv", "w") as f:
        f.write("file,session\n" + "".join(f"{p.name},field1\n" for p in raw.glob("*.png")))
    info = build([("team_photos", raw)], tmp_path / "out", data_yaml=tmp_path / "data.yaml", log=None)
    assert info["duplicate_groups"] == 1
    with pytest.raises(SystemExit):
        build([("team_photos", raw)], tmp_path / "out", data_yaml=tmp_path / "data.yaml", log=None)


def test_unknown_source_is_rejected(tmp_path):
    raw = synthetic_dataset(tmp_path / "raw", n=2)
    with pytest.raises(SystemExit):
        build([("mystery", raw)], tmp_path / "out", data_yaml=tmp_path / "data.yaml")
