"""Fixed regression cases.

Usage:
  python -m training.regression --model models/X/best.pt --record   # store this model as the baseline
  python -m training.regression --model models/Y/best.pt            # exit 1 if worse than the baseline
Worse = fewer weeds or crops found, or more crop-as-weed / false boxes, in any case.
"""
import argparse
import json
from pathlib import Path

import cv2

from inference.predictor import Predictor
from training.common import ROOT, load_yaml
from training.evaluate import crop_as_weed, match

DIR = ROOT / "tests" / "regression"


def load_cases():
    cases = load_yaml(DIR / "cases.yaml")["cases"]
    for c in cases:
        c["image_array"] = cv2.imread(str(DIR / "images" / c["image"]))
        if c["image_array"] is None:
            raise FileNotFoundError(c["image"])
    return cases


def run_cases(predictor):
    out = {}
    for c in load_cases():
        truth = [(t[0], t[1:]) for t in c["truth"]]
        dets = predictor.predict(c["image_array"], c["id"])["detections"]
        pairs, _, extra = match(truth, dets)
        found = [truth[i][0] for i, j in pairs if truth[i][0] == dets[j]["class_id"]]
        out[c["id"]] = {"crops_total": sum(t[0] == 0 for t in truth), "crops_found": found.count(0),
                        "weeds_total": sum(t[0] == 1 for t in truth), "weeds_found": found.count(1),
                        "crop_as_weed": len(crop_as_weed(truth, dets)), "false_boxes": len(extra)}
    return out


def regressions(now, base):
    bad = []
    for k, b in base.items():
        n = now.get(k)
        if n is None:
            bad.append(f"{k}: case missing")
            continue
        for f in ("crops_found", "weeds_found"):
            if n[f] < b[f]:
                bad.append(f"{k}: {f} {b[f]} -> {n[f]}")
        for f in ("crop_as_weed", "false_boxes"):
            if n[f] > b[f]:
                bad.append(f"{k}: {f} {b[f]} -> {n[f]}")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    now = run_cases(Predictor(a.model))
    print(json.dumps(now, indent=2))
    base = DIR / "baseline.json"
    if a.record:
        base.write_text(json.dumps({"model": Path(a.model).parent.name, "results": now}, indent=2))
        return
    bad = regressions(now, json.loads(base.read_text())["results"])
    print("\n".join(bad) or "No regressions.")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
