"""Evaluate a model on a split: metrics, safety errors, slices, latency, error gallery.

Usage:
  python -m training.evaluate --model models/X/best.pt --sweep            # choose thresholds on VAL
  python -m training.evaluate --model models/X/best.pt --sweep --apply    # ...and write configs/inference.yaml
  python -m training.evaluate --model models/X/best.pt --split test       # final report (do not tune on this)
Output: reports/model_evaluation.md, reports/metrics_<split>.json, reports/error_gallery/*.jpg
Operating-point matching: IoU >= 0.5, greedy by confidence, one prediction per ground-truth box.
"""
import argparse
import json
import re
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from inference.postprocessing import iou_matrix
from inference.predictor import Predictor
from inference.visualizer import draw
from training.common import ROOT, class_names, list_images, load_yaml, parse_label, resolve_data_yaml
from training.validate_dataset import label_path

IOU = 0.5


def load_split(data_yaml, split):
    with tempfile.TemporaryDirectory() as t:
        d = load_yaml(resolve_data_yaml(data_yaml, t))
    names = class_names()
    samples = []
    for p in list_images(Path(d["path"]) / d[split]):
        im = cv2.imread(str(p))
        h, w = im.shape[:2]
        rows, _ = parse_label(label_path(p), len(names))
        truth = [(c, [(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h])
                 for c, x, y, bw, bh in rows]
        samples.append((p, im, truth))
    return samples


def match(truth, dets):
    """Return (pairs [(truth_i, det_i)], unmatched truth ids, unmatched det ids). Class-agnostic."""
    pairs, used = [], set()
    if truth and dets:
        m = iou_matrix([t[1] for t in truth], [d["bbox_xyxy"] for d in dets])
        for j in sorted(range(len(dets)), key=lambda k: -dets[k]["confidence"]):
            free = [(m[i, j], i) for i in range(len(truth)) if i not in used and m[i, j] >= IOU]
            if free:
                # prefer a same-class truth when several overlap
                i = max(free, key=lambda f: (truth[f[1]][0] == dets[j]["class_id"], f[0]))[1]
                used.add(i)
                pairs.append((i, j))
    md = {j for _, j in pairs}
    return pairs, [i for i in range(len(truth)) if i not in used], [j for j in range(len(dets)) if j not in md]


def crop_as_weed(truth, dets, weed_id=1, crop_id=0):
    """Indices of ground-truth crops covered by a weed prediction that is not explained by a real weed."""
    weeds = [t[1] for t in truth if t[0] == weed_id]
    hit = set()
    for d in dets:
        if d["class_id"] != weed_id:
            continue
        b = d["bbox_xyxy"]
        if weeds and iou_matrix([b], weeds).max() >= IOU:
            continue
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        for i, (c, t) in enumerate(truth):
            if c == crop_id and (iou_matrix([b], [t])[0, 0] >= IOU or (t[0] <= cx <= t[2] and t[1] <= cy <= t[3])):
                hit.add(i)
    return hit


def score(samples, results):
    n = len(class_names())
    cm = np.zeros((n + 1, n + 1), int)          # [true][predicted]; index n = background / missed
    caw = 0
    for (_, _, truth), r in zip(samples, results):
        dets = r["detections"]
        pairs, miss, extra = match(truth, dets)
        for i, j in pairs:
            cm[truth[i][0], dets[j]["class_id"]] += 1
        for i in miss:
            cm[truth[i][0], n] += 1
        for j in extra:
            cm[n, dets[j]["class_id"]] += 1
        caw += len(crop_as_weed(truth, dets))
    per = {}
    for c, name in enumerate(class_names()):
        tp = int(cm[c, c])
        fp = int(cm[:, c].sum() - tp)
        support = int(cm[c].sum())
        p = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / support if support else 0.0
        per[name] = {"support": support, "tp": tp, "fp": fp, "fn": support - tp,
                     "precision": round(p, 3), "recall": round(rec, 3),
                     "f1": round(2 * p * rec / (p + rec), 3) if p + rec else 0.0}
    return {"per_class": per, "confusion": cm.tolist(), "crop_as_weed": caw}


def run(predictor, samples):
    return [predictor.predict(im, p.stem) for p, im, _ in samples]


def with_conf(results, conf):
    return [{**r, "detections": [d for d in r["detections"] if d["confidence"] >= conf[d["class_name"]]]}
            for r in results]


def sweep(predictor, samples, apply=False):
    """Crop threshold maximises F2 (favour finding crops). Weed threshold maximises F0.5 (favour precision)."""
    names = class_names()
    predictor.cfg = {**predictor.cfg, "confidence": {n: 0.05 for n in names}}
    raw = run(predictor, samples)
    table, best, chosen = [], {"crop": -1, "weed": -1}, {}
    beta = {"crop": 2.0, "weed": 0.5}
    for t in [round(x, 2) for x in np.arange(0.10, 0.85, 0.05)]:
        s = score(samples, with_conf(raw, {n: t for n in names}))
        table.append((t, s))
        for n in names:
            p, r = s["per_class"][n]["precision"], s["per_class"][n]["recall"]
            f = (1 + beta[n] ** 2) * p * r / (beta[n] ** 2 * p + r) if p + r else 0
            if f > best[n] + 1e-9:
                best[n], chosen[n] = f, float(t)
    lines = ["| conf | crop P | crop R | weed P | weed R | crop-as-weed |", "|---|---|---|---|---|---|"]
    for t, s in table:
        c, w = s["per_class"]["crop"], s["per_class"]["weed"]
        lines.append(f"| {t:.2f} | {c['precision']} | {c['recall']} | {w['precision']} | {w['recall']} | {s['crop_as_weed']} |")
    print("\n".join(lines), "\nchosen:", chosen)
    if apply:
        path = ROOT / "configs" / "inference.yaml"
        new = re.sub(r"confidence: \{.*\}", f"confidence: {{crop: {chosen['crop']}, weed: {chosen['weed']}}}",
                     path.read_text())
        path.write_text(new)
    (ROOT / "reports" / "threshold_sweep.md").write_text(
        "# Threshold sweep (validation split)\n\nRule: crop = max F2, weed = max F0.5.\n\n"
        + "\n".join(lines) + f"\n\nChosen: {chosen}\n", encoding="utf-8")
    return chosen


def slices(samples, results):
    bright = np.array([cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).mean() for _, im, _ in samples])
    lo, hi = np.percentile(bright, [33, 67])
    groups = {"darkest third": bright <= lo, "middle third": (bright > lo) & (bright < hi),
              "brightest third": bright >= hi}
    out = {}
    for k, m in groups.items():
        sub = score([s for s, f in zip(samples, m) if f], [r for r, f in zip(results, m) if f])
        out[k] = {"images": int(m.sum()), **{n: v["recall"] for n, v in sub["per_class"].items()}}
    sizes = {"small (<1% of image)": (0, .01), "medium (1-10%)": (.01, .1), "large (>10%)": (.1, 2)}
    size_recall = {k: [0, 0] for k in sizes}
    for (_, im, truth), r in zip(samples, results):
        found = {i for i, j in match(truth, r["detections"])[0] if truth[i][0] == r["detections"][j]["class_id"]}
        for i, (_, b) in enumerate(truth):
            a = (b[2] - b[0]) * (b[3] - b[1]) / (im.shape[0] * im.shape[1])
            for k, (mn, mx) in sizes.items():
                if mn <= a < mx:
                    size_recall[k][0] += i in found
                    size_recall[k][1] += 1
    return out, size_recall


def by_source(samples, results):
    """Metrics per source dataset (files are named <source>__<original name> in the combined set)."""
    groups = {}
    for s, r in zip(samples, results):
        name = s[0].name
        groups.setdefault(name.split("__")[0] if "__" in name else "other", []).append((s, r))
    return {k: {"images": len(v), **score([s for s, _ in v], [r for _, r in v])} for k, v in sorted(groups.items())}


def perturbations(predictor, samples):
    """SYNTHETIC lighting/angle changes applied to real images. Not a substitute for field data."""
    def dark(im, truth):
        return cv2.convertScaleAbs(im, alpha=0.4), truth

    def bright(im, truth):
        return cv2.convertScaleAbs(im, alpha=1.4, beta=30), truth

    def blur(im, truth):
        return cv2.GaussianBlur(im, (0, 0), 2.5), truth

    def rot(im, truth):
        h, w = im.shape[:2]
        return cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE), [(c, [h - b[3], b[0], h - b[1], b[2]]) for c, b in truth]

    out = {}
    for name, fn in [("dark x0.4", dark), ("over-exposed", bright), ("blur sigma 2.5", blur), ("rotated 90", rot)]:
        mod = []
        for p, im, truth in samples:
            i2, t2 = fn(im, truth)
            mod.append((p, i2, t2))
        out[name] = score(mod, run(predictor, mod))
    return out


def gallery(samples, results, out_dir, per_kind=8):
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        if old.name.startswith(("crop_as_weed", "missed_weed", "missed_crop", "false_box", "wrong_class")):
            old.unlink()
    names, count = class_names(), {}
    for (p, im, truth), r in zip(samples, results):
        dets = r["detections"]
        pairs, miss, extra = match(truth, dets)
        kinds = set()
        if crop_as_weed(truth, dets):
            kinds.add("crop_as_weed")
        kinds |= {f"missed_{names[truth[i][0]]}" for i in miss}
        if extra:
            kinds.add("false_box")
        if any(truth[i][0] != dets[j]["class_id"] for i, j in pairs):
            kinds.add("wrong_class")
        for k in kinds:
            if count.get(k, 0) < per_kind:
                count[k] = count.get(k, 0) + 1
                cv2.imwrite(str(out_dir / f"{k}_{p.stem}.jpg"),
                            draw(im, r, [(names[c], b) for c, b in truth]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return count


def latency(predictor, samples, n=40):
    predictor.predict(samples[0][1], "warmup")
    t = []
    for k in range(n):
        s = time.perf_counter()
        predictor.predict(samples[k % len(samples)][1], "bench")
        t.append((time.perf_counter() - s) * 1000)
    return {"median_ms": round(float(np.median(t)), 1), "p95_ms": round(float(np.percentile(t, 95)), 1), "runs": n}


def ultralytics_map(model_path, data_yaml, split, imgsz):
    from ultralytics import YOLO
    with tempfile.TemporaryDirectory() as t:
        m = YOLO(str(model_path)).val(data=str(resolve_data_yaml(data_yaml, t)), split=split, imgsz=imgsz,
                                      plots=True, project=str(ROOT / "runs"), name=f"eval_{split}",
                                      exist_ok=True, workers=0, device="cpu", verbose=False)
    per = {}
    for k, c in enumerate(m.box.ap_class_index):
        p, r, ap50, ap = m.box.class_result(k)
        per[class_names()[int(c)]] = {"precision": round(float(p), 3), "recall": round(float(r), 3),
                                      "f1": round(float(2 * p * r / (p + r)) if p + r else 0.0, 3),
                                      "mAP50": round(float(ap50), 3), "mAP50_95": round(float(ap), 3)}
    return {"per_class": per, "mAP50": round(float(m.box.map50), 3), "mAP50_95": round(float(m.box.map), 3),
            "plots": str(m.save_dir)}


def report(m):
    names = class_names()
    o = m["operating_point"]
    t = ["# Model evaluation", "",
         f"- Model: `{m['model']}` ({m['size_mb']} MB PyTorch checkpoint)",
         f"- Split: **{m['split']}**, {m['images']} images (no scene shared with other splits), "
         f"{m['boxes']} labelled boxes, dataset `{m['dataset_version']}`",
         f"- Thresholds: {m['confidence']}, NMS IoU {m['nms_iou']}", "",
         "## Threshold-free metrics (Ultralytics val)",
         "| Class | Precision | Recall | F1 | mAP@0.5 | mAP@0.5:0.95 |", "|---|---|---|---|---|---|"]
    for n, v in m["ap"]["per_class"].items():
        t.append(f"| {n} | {v['precision']} | {v['recall']} | {v['f1']} | {v['mAP50']} | {v['mAP50_95']} |")
    t += [f"| all | | | | {m['ap']['mAP50']} | {m['ap']['mAP50_95']} |",
          "", "(P/R in this table are at Ultralytics' own best-F1 threshold.)", "",
          "## At the configured thresholds (what the phone would do)",
          "| Class | Boxes | TP | FP | FN | Precision | Recall | F1 |", "|---|---|---|---|---|---|---|---|"]
    for n, v in o["per_class"].items():
        t.append(f"| {n} | {v['support']} | {v['tp']} | {v['fp']} | {v['fn']} | {v['precision']} | {v['recall']} | {v['f1']} |")
    lab = names + ["background/none"]
    t += ["", "## Confusion matrix (rows = truth, columns = prediction)",
          "| | " + " | ".join(lab) + " |", "|" + "---|" * (len(lab) + 1)]
    t += [f"| {lab[i]} | " + " | ".join(map(str, row)) + " |" for i, row in enumerate(o["confusion"])]
    t += ["", "## Safety-critical: crop predicted as weed",
          f"**{o['crop_as_weed']} of {o['per_class']['crop']['support']} crop boxes** had a weed box on them.",
          "This counts weed boxes overlapping a crop (IoU >= 0.5 or centred inside it) that no real weed explains.",
          "", "## By source dataset",
          "| Source | Images | crop P | crop R | weed P | weed R | crop-as-weed |", "|---|---|---|---|---|---|---|"]
    t += [f"| {k} | {v['images']} | {v['per_class']['crop']['precision']} | {v['per_class']['crop']['recall']} | "
          f"{v['per_class']['weed']['precision']} | {v['per_class']['weed']['recall']} | {v['crop_as_weed']} |"
          for k, v in m["sources"].items()]
    t += ["", "## Recall by box size", "| Size | Found / total |", "|---|---|"]
    t += [f"| {k} | {a} / {b} |" for k, (a, b) in m["size_recall"].items()]
    t += ["", "## Recall by image brightness", "| Group | Images | " + " | ".join(names) + " |",
          "|---|---|" + "---|" * len(names)]
    t += [f"| {k} | {v['images']} | " + " | ".join(str(v[n]) for n in names) + " |"
          for k, v in m["brightness"].items()]
    t += ["", "## Synthetic perturbations of the same images (not field evidence)",
          "| Change | crop recall | weed recall | weed precision | crop-as-weed |", "|---|---|---|---|---|"]
    t += [f"| {k} | {v['per_class']['crop']['recall']} | {v['per_class']['weed']['recall']} | "
          f"{v['per_class']['weed']['precision']} | {v['crop_as_weed']} |" for k, v in m["perturbations"].items()]
    t += ["", "## Latency and size",
          f"Median {m['latency']['median_ms']} ms, p95 {m['latency']['p95_ms']} ms per frame "
          f"(preprocess + model + NMS, {m['machine']}). **This is not phone performance.**", "",
          "## Error gallery", f"`reports/error_gallery/` (white = ground truth): {m['gallery']}", ""]
    return "\n".join(t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", default=ROOT / "configs" / "data.yaml")
    ap.add_argument("--split", default="test", choices=["val", "test"])
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    pred = Predictor(a.model)
    if a.sweep:
        sweep(pred, load_split(a.data, "val"), a.apply)
        return
    import os
    import platform
    samples = load_split(a.data, a.split)
    results = run(pred, samples)
    bright, size_recall = slices(samples, results)
    with tempfile.TemporaryDirectory() as t:
        root = Path(load_yaml(resolve_data_yaml(a.data, t))["path"])
    m = {"model": Path(a.model).resolve().relative_to(ROOT).as_posix()
         if Path(a.model).resolve().is_relative_to(ROOT) else str(a.model),
         "size_mb": round(Path(a.model).stat().st_size / 1e6, 2), "split": a.split, "images": len(samples),
         "boxes": sum(len(s[2]) for s in samples),
         "dataset_version": json.loads((root / "dataset_info.json").read_text())["dataset_version"],
         "confidence": pred.cfg["confidence"], "nms_iou": pred.cfg["nms_iou"],
         "operating_point": score(samples, results), "brightness": bright, "size_recall": size_recall,
         "perturbations": perturbations(pred, samples), "sources": by_source(samples, results),
         "gallery": gallery(samples, results, ROOT / "reports" / "error_gallery"),
         "latency": latency(pred, samples),
         "machine": f"{platform.machine()} CPU, {os.cpu_count()} cores",
         "ap": ultralytics_map(a.model, a.data, a.split, pred.input_size)}
    (ROOT / "reports" / f"metrics_{a.split}.json").write_text(json.dumps(m, indent=2))
    md = report(m)
    (ROOT / "reports" / "model_evaluation.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
