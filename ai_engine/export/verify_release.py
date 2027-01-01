"""Verify a release on this machine: file hashes, inference in every format, agreement, speed and size.

  python -m export.verify_release --release releases/0.2.0      # run from ai_engine/

A format whose runtime is not installed is reported as NOT RUN, never as passed.
Writes reports/phase4/verification_<system>.md and .json. Exit code 1 on any FAIL.
"""
import argparse
import datetime as dt
import hashlib
import importlib.metadata as md
import json
import platform
import statistics
import sys
import time
from pathlib import Path

import cv2

from export.parity_check import compare
from inference.postprocessing import iou_matrix
from inference.predictor import ModelLoadError, Predictor
from inference.schema import validate_result
from training.common import ROOT, list_images

FORMATS = {"pytorch": "weights/best.pt", "onnx": "mobile/nirai.onnx", "tflite": "mobile/nirai.tflite"}


def check_hashes(release):
    manifest = json.loads((release / "manifest.json").read_text())["sha256"]
    return [name for name, h in manifest.items()
            if not (release / name).is_file() or hashlib.sha256((release / name).read_bytes()).hexdigest() != h]


def check_detections(result, labels, thresholds):
    """Problems with coordinates, class mapping or confidence in one result (empty list = fine)."""
    bad = []
    for d in result["detections"]:
        x1, y1, x2, y2 = d["bbox_xyxy"]
        if not (0 <= x1 < x2 <= result["image_width"] and 0 <= y1 < y2 <= result["image_height"]):
            bad.append(f"box outside image or inverted: {d['bbox_xyxy']}")
        if not 0 <= d["class_id"] < len(labels) or labels[d["class_id"]] != d["class_name"]:
            bad.append(f"class id {d['class_id']} does not match name {d['class_name']}")
        elif not thresholds[d["class_name"]] - 1e-4 <= d["confidence"] <= 1:
            bad.append(f"confidence {d['confidence']} outside threshold..1")
    return bad


def mapping_iou(predictor, image):
    """Worst IoU between expected and returned boxes for frames that give the model identical pixels.

    A 416-wide frame is predicted, then (a) enlarged exactly 2x by pixel repetition, so boxes must double,
    and (b) trimmed of grey top and bottom bands that letterboxing re-adds, so boxes must shift up.
    """
    size, band = predictor.input_size, 52
    base = cv2.resize(image, (size, size), interpolation=cv2.INTER_LINEAR)
    base[:band] = base[-band:] = 114

    def run(frame):
        return predictor.predict(frame, "m")["detections"]
    ref = run(base)
    big = cv2.resize(base, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cases = [(run(big), [[2 * v for v in d["bbox_xyxy"]] for d in ref]),
             (run(base[band:-band]),
              [[x1, max(y1 - band, 0), x2, min(y2 - band, size - 2 * band)]
               for x1, y1, x2, y2 in (d["bbox_xyxy"] for d in ref)])]
    worst = 1.0
    for got, want in cases:
        if len(got) != len(want):
            return 0.0
        for d, box in zip(ref, want):
            same = [g["bbox_xyxy"] for g in got if g["class_id"] == d["class_id"]]
            worst = min(worst, float(iou_matrix([box], same).max()) if same else 0.0)
    return worst


def version(package):
    try:
        return md.version(package)
    except md.PackageNotFoundError:
        return "not installed"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", default="releases/0.2.0")
    ap.add_argument("--runs", type=int, default=50, help="timed frames per format")
    a = ap.parse_args()
    release = ROOT / a.release
    labels = (release / "labels.txt").read_text().split()
    checks, rows, info = {}, [], {}
    bad_files = check_hashes(release)
    checks["release files match manifest.json"] = "FAIL " + ", ".join(bad_files) if bad_files else "PASS"

    fixed = list_images(ROOT / "tests" / "regression" / "images")
    test_dir = ROOT / "data" / "processed" / "v2" / "images" / "test"
    test = list_images(test_dir) if test_dir.is_dir() else []
    images = {p: cv2.imread(str(p)) for p in fixed + test}
    expected = json.loads((release / "evidence" / "parity_expected.json").read_text())

    outputs = {}
    for fmt, rel in FORMATS.items():
        try:
            start = time.perf_counter()
            p = Predictor(release / rel)
            load = time.perf_counter() - start
        except ModelLoadError as e:
            missing = "No module named" in str(e)
            checks[f"{fmt}: inference"] = f"{'NOT RUN' if missing else 'FAIL'} ({e})"
            continue
        out, problems = {}, []
        for path, im in images.items():
            result = validate_result(p.predict(im, path.stem))
            out[path] = result["detections"]
            problems += check_detections(result, labels, p.cfg["confidence"])
        checks[f"{fmt}: inference, boxes, classes, confidence ({len(images)} images)"] = \
            f"FAIL {problems[:3]}" if problems else "PASS"
        worst = min(mapping_iou(p, images[x]) for x in fixed)
        checks[f"{fmt}: boxes map back to frame pixels (scale and offset, worst IoU {worst:.3f})"] = \
            "PASS" if worst >= 0.99 else "FAIL"
        changed = sum(len(p.predict(cv2.resize(images[x], None, fx=2, fy=2), "big")["detections"]) != len(out[x])
                      for x in fixed)
        info[fmt] = f"{changed}/{len(fixed)}"
        frames = [images[x] for x in fixed]
        for im in frames[:3]:
            p.predict(im, "warmup")
        ms = []
        for i in range(a.runs):
            start = time.perf_counter()
            p.predict(frames[i % len(frames)], "t")
            ms.append((time.perf_counter() - start) * 1000)
        ms.sort()
        outputs[fmt] = out
        rows.append({"format": fmt, "size_mb": round((release / rel).stat().st_size / 1e6, 2),
                     "load_s": round(load, 2), "median_ms": round(statistics.median(ms), 1),
                     "p95_ms": round(ms[int(0.95 * (len(ms) - 1))], 1)})

    def agreement(name, ref, other, paths):
        res = [compare(ref[x], other[x]) for x in paths]
        n = sum(r[0] for r in res)
        matched = [r for r in res if r[0]]
        checks[name] = (f"{'PASS' if n == len(paths) else 'FAIL'} {n}/{len(paths)} images; worst IoU "
                        f"{min((r[1] for r in matched), default=0):.3f}, worst confidence difference "
                        f"{max((r[2] for r in matched), default=1):.4f} (over matching images)")

    for fmt in ("onnx", "tflite"):
        if fmt in outputs and "pytorch" in outputs:
            agreement(f"{fmt} vs pytorch", outputs["pytorch"], outputs[fmt], list(images))
    for fmt, out in outputs.items():
        agreement(f"{fmt} vs expected output shipped in the release", {x: expected[x.name] for x in fixed},
                  out, fixed)

    env = {"when": dt.datetime.now().isoformat(timespec="seconds"), "system": platform.platform(),
           "processor": platform.processor(), "python": platform.python_version(),
           **{k: version(k) for k in ("torch", "ultralytics", "onnxruntime", "ai-edge-litert", "numpy",
                                      "opencv-python")}}
    text = ["# Release verification", "", f"Release `{a.release}`.", "", "## Environment", ""]
    text += [f"- {k}: {v}" for k, v in env.items()]
    text += ["", "## Checks", "", "| Check | Result |", "|---|---|"]
    text += [f"| {k} | {v.replace('|', '/')} |" for k, v in checks.items()]
    text += ["", "## Speed and size", "",
             f"CPU, one frame at a time, {a.runs} frames after warm-up, includes preprocessing and NMS.", "",
             "| Format | Size MB | Load s | Median ms | 95th percentile ms |", "|---|---|---|---|---|"]
    text += [f"| {r['format']} | {r['size_mb']} | {r['load_s']} | {r['median_ms']} | {r['p95_ms']} |" for r in rows]
    text += ["", "## Resolution sensitivity (information, not pass/fail)", "",
             "Fixed images whose number of detections changes when the same photo is enlarged 2x (bilinear):", ""]
    text += [f"- {k}: {v}" for k, v in info.items()]
    out_dir = ROOT / "reports" / "phase4"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"verification_{platform.system().lower()}"
    (out_dir / f"{stem}.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    (out_dir / f"{stem}.json").write_text(json.dumps({"environment": env, "checks": checks, "speed": rows,
                                                  "resolution_sensitivity": info}, indent=2))
    print("\n".join(text))
    sys.exit(1 if any(v.startswith("FAIL") for v in checks.values()) else 0)


if __name__ == "__main__":
    main()
