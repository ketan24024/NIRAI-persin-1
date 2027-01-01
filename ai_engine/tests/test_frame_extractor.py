import csv

import cv2
import numpy as np
import pytest

from tools.video_frame_extractor import extract


def video(path, frames, fps=10):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (160, 120))
    for f in frames:
        w.write(f)
    w.release()
    return path


def noise(seed):
    r = np.random.default_rng(seed)
    return cv2.resize(r.integers(0, 255, (12, 16, 3), dtype=np.uint8), (160, 120), interpolation=cv2.INTER_NEAREST)


def test_extracts_at_interval_and_records_source(tmp_path):
    v = video(tmp_path / "clip.avi", [noise(i) for i in range(20)])
    rows = extract(v, tmp_path / "out", session="s1", every_s=1.0)
    assert [r["time_s"] for r in rows] == [0.0, 1.0]
    saved = list(csv.DictReader(open(tmp_path / "out" / "manifest.csv")))
    assert saved[0]["source_video"] == "clip.avi" and saved[0]["session"] == "s1"
    assert saved[0]["review_status"] == "not reviewed"
    assert (tmp_path / "out" / saved[0]["file"]).is_file()


def test_drops_blurry_and_near_duplicate_frames(tmp_path):
    blurry = np.full((120, 160, 3), 128, np.uint8)
    v = video(tmp_path / "c.avi", [noise(1), blurry, noise(1), noise(2)])
    rows = extract(v, tmp_path / "out", session="s", every_s=0.1)
    assert [r["frame_index"] for r in rows] == [0, 3]


def test_never_overwrites_and_rejects_unreadable_video(tmp_path):
    v = video(tmp_path / "c.avi", [noise(1)])
    extract(v, tmp_path / "out", session="s")
    with pytest.raises(FileExistsError):
        extract(v, tmp_path / "out", session="s")
    (tmp_path / "bad.avi").write_bytes(b"junk")
    with pytest.raises(ValueError):
        extract(tmp_path / "bad.avi", tmp_path / "o2", session="s")
