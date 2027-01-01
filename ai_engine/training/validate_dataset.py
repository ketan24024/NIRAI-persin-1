"""Validate images and YOLO labels.

Usage:  python -m training.validate_dataset data/raw/sesame_cc0
Input:  folder of images, each with a same-named .txt label beside it
        (or in a parallel labels/ folder for a processed dataset).
Output: JSON summary on stdout. Exit code 1 if any error is found.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from training.common import class_names, list_images, parse_label

MIN_SIDE = 64


def label_path(image_path):
    p = Path(image_path)
    parts = list(p.parts)
    if "images" in parts:
        i = len(parts) - 1 - parts[::-1].index("images")
        parts[i] = "labels"
        return Path(*parts).with_suffix(".txt")
    return p.with_suffix(".txt")


def validate_image(path):
    """Return (image_or_None, error_or_None)."""
    data = Path(path).read_bytes()
    if not data:
        return None, "empty file"
    if data[:2] == b"\xff\xd8" and not data.rstrip(b"\x00").endswith(b"\xff\xd9"):
        return None, "truncated JPEG"
    im = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        return None, "cannot decode"
    if min(im.shape[:2]) < MIN_SIDE:
        return None, f"too small: {im.shape[1]}x{im.shape[0]}"
    return im, None


def validate(folder, nc=None):
    nc = nc or len(class_names())
    report = {"images": 0, "errors": [], "missing_labels": [], "empty_labels": 0,
              "exact_duplicates": [], "dimensions": {}, "boxes_per_class": [0] * nc}
    seen = {}
    for path in list_images(folder):
        report["images"] += 1
        im, err = validate_image(path)
        if err:
            report["errors"].append(f"{path.name}: {err}")
            continue
        key = f"{im.shape[1]}x{im.shape[0]}"
        report["dimensions"][key] = report["dimensions"].get(key, 0) + 1
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            report["exact_duplicates"].append([seen[digest], path.name])
        seen.setdefault(digest, path.name)
        lab = label_path(path)
        if not lab.exists():
            report["missing_labels"].append(path.name)
            continue
        rows, errs = parse_label(lab, nc)
        report["errors"] += [f"{lab.name}: {e}" for e in errs]
        report["empty_labels"] += not rows and not errs
        for r in rows:
            report["boxes_per_class"][r[0]] += 1
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    a = ap.parse_args()
    if not Path(a.folder).is_dir():
        sys.exit(f"Folder not found: {a.folder}")
    r = validate(a.folder)
    print(json.dumps(r, indent=2))
    sys.exit(1 if r["errors"] or r["missing_labels"] or not r["images"] else 0)


if __name__ == "__main__":
    main()
