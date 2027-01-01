"""Compare models on the VALIDATION split and pick thresholds there. The test split is never read.

Usage:  python -m training.compare_experiments --model releases/0.2.0/weights/best.pt:416 --model models/X/best.pt:640
Each model is PATH:IMGSZ. Threshold rule: weed = max F1 (balanced), crop = max F2 (favour finding crops).
Output: reports/v3/experiments.md and experiments.json (entries for other models already there are kept).
"""
import argparse
import json
from pathlib import Path

from inference.predictor import Predictor
from training.common import ROOT, class_names
from training.evaluate import load_split, run, score, ultralytics_map, with_conf

GRID = [round(0.05 * i, 2) for i in range(1, 17)]
BETA = {"crop": 2.0, "weed": 1.0}


def fbeta(p, r, beta):
    return (1 + beta ** 2) * p * r / (beta ** 2 * p + r) if p + r else 0.0


def pick(samples, raw):
    names = class_names()
    table = {t: score(samples, with_conf(raw, {n: t for n in names})) for t in GRID}
    chosen = {n: max(GRID, key=lambda t: fbeta(table[t]["per_class"][n]["precision"],
                                               table[t]["per_class"][n]["recall"], BETA[n])) for n in names}
    return chosen, table


def evaluate_model(path, imgsz, data, samples):
    pred = Predictor(path, config=ROOT / "configs" / "inference.yaml")
    pred.input_size = imgsz
    pred.cfg = {**pred.cfg, "confidence": {n: 0.05 for n in class_names()}}
    raw = run(pred, samples)
    chosen, table = pick(samples, raw)
    return {"imgsz": imgsz, "ap": ultralytics_map(path, data, "val", imgsz), "thresholds": chosen,
            "operating_point": score(samples, with_conf(raw, chosen)),
            "weed_curve": {str(t): {k: s["per_class"]["weed"][k] for k in ("precision", "recall", "f1")}
                           for t, s in table.items()}}


def markdown(results):
    lines = ["# Experiment comparison (validation split only)", "",
             "Thresholds: weed = max F1, crop = max F2, both chosen on validation.", "",
             "| model | size | weed AP50 | weed AP50-95 | crop AP50 | mAP50 | weed conf | weed P | weed R | weed F1 "
             "| crop P | crop R | crop-as-weed | weed R at 0.05 |", "|" + "---|" * 14]
    for name, r in results.items():
        ap, op, th = r["ap"], r["operating_point"], r["thresholds"]
        w, c = op["per_class"]["weed"], op["per_class"]["crop"]
        lines.append(f"| {name} | {r['imgsz']} | {ap['per_class']['weed']['mAP50']} | "
                     f"{ap['per_class']['weed']['mAP50_95']} | {ap['per_class']['crop']['mAP50']} | {ap['mAP50']} | "
                     f"{th['weed']} | {w['precision']} | {w['recall']} | {w['f1']} | {c['precision']} | "
                     f"{c['recall']} | {op['crop_as_weed']} | {r['weed_curve']['0.05']['recall']} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", action="append", required=True, help="PATH:IMGSZ")
    ap.add_argument("--data", default=ROOT / "configs" / "data.yaml")
    a = ap.parse_args()
    out = ROOT / "reports" / "v3"
    out.mkdir(parents=True, exist_ok=True)
    store = out / "experiments.json"
    results = json.loads(store.read_text()) if store.exists() else {}
    samples = load_split(a.data, "val")
    for spec in a.model:
        path, imgsz = spec.rsplit(":", 1)
        p = Path(path)
        name = f"release_{p.parents[1].name}" if p.parent.name == "weights" else p.parent.name
        results[name] = evaluate_model(p, int(imgsz), a.data, samples)
        store.write_text(json.dumps(results, indent=2))
    (out / "experiments.md").write_text(markdown(results), encoding="utf-8")
    print(markdown(results))


if __name__ == "__main__":
    main()
