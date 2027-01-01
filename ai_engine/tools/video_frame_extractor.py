"""Take selected frames from a recorded video for labelling.

  python -m tools.video_frame_extractor clip.mp4 data/field_sessions/<session> --session <session> --every 1.0

A frame is sampled every --every seconds (or, with --scene-change, when the picture has changed that much),
then dropped if it is blurry or a near-duplicate of one already kept. Output: JPEG frames and manifest.csv.
Nothing is labelled and nothing is added to a dataset: a person must review every frame first.
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

FIELDS = ["file", "source_video", "session", "frame_index", "time_s", "width", "height", "sharpness",
          "review_status"]


def sharpness(image):
    return float(cv2.Laplacian(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


def dhash(image):
    g = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
    return (g[:, 1:] > g[:, :-1]).ravel()


def extract(video, out, session, every_s=1.0, scene_change=None, min_sharpness=50.0, duplicate_bits=4):
    video, out = Path(video), Path(out)
    if (out / "manifest.csv").exists():
        raise FileExistsError(f"{out} already holds an extraction; choose a new folder")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError(f"cannot read video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(every_s * fps))
    rows, hashes, previous, i = [], [], None, -1
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            i += 1
            if scene_change is None:
                if i % step:
                    continue
            else:
                small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (64, 48)).astype(np.int16)
                if previous is not None and np.abs(small - previous).mean() < scene_change:
                    continue
                previous = small
            s = sharpness(frame)
            h = dhash(frame)
            if s < min_sharpness or any(int((h != k).sum()) <= duplicate_bits for k in hashes):
                continue
            hashes.append(h)
            name = f"{session}_{video.stem}_{i:06d}.jpg"
            out.mkdir(parents=True, exist_ok=True)
            if (out / name).exists() or not cv2.imwrite(str(out / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                raise FileExistsError(f"could not write new file {out / name}")
            rows.append(dict(zip(FIELDS, [name, video.name, session, i, round(i / fps, 2), frame.shape[1],
                                          frame.shape[0], round(s, 1), "not reviewed"])))
    finally:
        cap.release()
    if i < 0:
        raise ValueError(f"no frames in video: {video}")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--session", required=True)
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--scene-change", type=float, help="mean grey-level change (e.g. 12) instead of --every")
    ap.add_argument("--min-sharpness", type=float, default=50.0)
    ap.add_argument("--duplicate-bits", type=int, default=4)
    a = ap.parse_args()
    rows = extract(a.video, a.out, a.session, a.every, a.scene_change, a.min_sharpness, a.duplicate_bits)
    print(f"kept {len(rows)} frames in {a.out}")


if __name__ == "__main__":
    main()
