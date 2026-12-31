"""Compare exported models with the PyTorch checkpoint on a fixed image set.

Usage:  python -m export.parity_check --reference models/X/best.pt --exported export/artifacts/X/nirai.tflite ...
Fixed set: every image in tests/regression/images. Pass = same number of detections, same classes,
box IoU >= 0.95 and confidence difference <= 0.02 for every detection.
Output: reports/export_parity_report.md
"""
import argparse
from pathlib import Path

import cv2

from inference.postprocessing import iou_matrix
from inference.predictor import Predictor
from training.common import ROOT, list_images

MIN_IOU, MAX_DCONF = 0.95, 0.02


def compare(ref, other):
    """Return (ok, min_iou, max_conf_diff) for two detection lists."""
    if len(ref) != len(other):
        return False, 0.0, 1.0
    left, min_iou, max_d = list(other), 1.0, 0.0
    for r in ref:
        same = [d for d in left if d["class_id"] == r["class_id"]]
        if not same:
            return False, 0.0, 1.0
        ious = iou_matrix([r["bbox_xyxy"]], [d["bbox_xyxy"] for d in same])[0]
        best = same[int(ious.argmax())]
        left.remove(best)
        min_iou = min(min_iou, float(ious.max()))
        max_d = max(max_d, abs(r["confidence"] - best["confidence"]))
    return min_iou >= MIN_IOU and max_d <= MAX_DCONF, min_iou, max_d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--exported", nargs="+", required=True)
    ap.add_argument("--images", default=ROOT / "tests" / "regression" / "images")
    a = ap.parse_args()
    images = list_images(a.images)
    if not images:
        raise SystemExit("No parity images found.")
    ref = Predictor(a.reference)
    base = {p: ref.predict(cv2.imread(str(p)), p.stem)["detections"] for p in images}
    lines = ["# Export parity report", "",
             f"Reference: `{a.reference}`. {len(images)} fixed images, "
             f"{sum(map(len, base.values()))} reference detections.",
             f"Pass rule: same count and classes, box IoU >= {MIN_IOU}, confidence difference <= {MAX_DCONF}.", "",
             "| Exported model | Images matching | Worst IoU | Worst confidence diff | Result |", "|---|---|---|---|---|"]
    all_ok = True
    for path in a.exported:
        p2 = Predictor(path)
        rows = [compare(base[p], p2.predict(cv2.imread(str(p)), p.stem)["detections"]) for p in images]
        n = sum(r[0] for r in rows)
        all_ok &= n == len(images)
        lines.append(f"| `{Path(path).name}` ({Path(path).stat().st_size / 1e6:.1f} MB) | {n}/{len(images)} | "
                     f"{min(r[1] for r in rows):.3f} | {max(r[2] for r in rows):.4f} | "
                     f"{'PASS' if n == len(images) else 'FAIL'} |")
    lines += ["", "Parity was checked on a PC with the same Python preprocessing and NMS. It verifies the exported",
              "network and decoding, **not** the Android code, which must be checked against",
              "`export/parity_expected.json` on the phone.", ""]
    (ROOT / "reports" / "export_parity_report.md").write_text("\n".join(lines), encoding="utf-8")
    import json
    (ROOT / "export" / "parity_expected.json").write_text(
        json.dumps({p.name: d for p, d in base.items()}, indent=2))
    print("\n".join(lines))
    raise SystemExit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
