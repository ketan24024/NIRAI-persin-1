"""Reproducible YOLO training.

Usage (from ai_engine/):
  python -m training.train                              # settings from configs/train.yaml
  python -m training.train --epochs 40 --device 0
  python -m training.train --smoke-test                 # SYNTHETIC data, 1 epoch, proves the code runs
Output: runs/<name>/ (logs, curves, args.yaml), models/<name>/best.pt + experiment.json +
training_report.md (or the path in the config key `report`). The config key `overrides` passes augmentation or
optimiser settings straight to Ultralytics. Existing experiments are never overwritten.
"""
import argparse
import csv
import datetime as dt
import json
import platform
import shutil
import tempfile
from pathlib import Path

from training.common import ROOT, load_yaml, resolve_data_yaml, synthetic_dataset


def environment():
    import torch
    import ultralytics
    cuda = torch.cuda.is_available()
    return {"python": platform.python_version(), "platform": platform.platform(),
            "torch": torch.__version__, "ultralytics": ultralytics.__version__,
            "cuda_available": cuda, "cuda_version": torch.version.cuda if cuda else None,
            "gpu": torch.cuda.get_device_name(0) if cuda else None}


def smoke_test():
    from ultralytics import YOLO
    from training.prepare_dataset import build
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        raw = synthetic_dataset(t / "raw", n=24)
        build([("team_photos", raw)], t / "ds", data_yaml=t / "data.yaml", log=None)
        data = resolve_data_yaml(t / "data.yaml", t)
        YOLO("yolo11n.yaml").train(data=str(data), epochs=1, imgsz=160, batch=4, device="cpu",
                                   workers=0, project=str(t / "runs"), name="smoke", plots=False,
                                   verbose=False)
    print("SMOKE TEST PASSED (synthetic shapes; this is NOT a trained weed model).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=ROOT / "configs" / "train.yaml")
    for k in ("epochs", "imgsz", "batch", "workers"):
        ap.add_argument(f"--{k}", type=int)
    ap.add_argument("--device")
    ap.add_argument("--name")
    ap.add_argument("--hours", type=float, help="stop after this many hours")
    ap.add_argument("--smoke-test", action="store_true")
    a = ap.parse_args()
    if a.smoke_test:
        return smoke_test()

    import torch
    from ultralytics import YOLO
    cfg = load_yaml(a.config)
    for k in ("epochs", "imgsz", "batch", "workers", "device"):
        if getattr(a, k) is not None:
            cfg[k] = getattr(a, k)
    if cfg["device"] == "auto":
        cfg["device"] = "0" if torch.cuda.is_available() else "cpu"
    name = a.name or f"{cfg['experiment']}_{dt.datetime.now():%Y%m%d-%H%M}"
    out, run = ROOT / "models" / name, ROOT / "runs" / name
    if out.exists() or run.exists():
        raise SystemExit(f"Experiment '{name}' already exists; choose another --name.")
    env = environment()
    print(json.dumps(env, indent=2))
    data = resolve_data_yaml(ROOT / cfg["data"], out)
    info = json.loads((Path(load_yaml(data)["path"]) / "dataset_info.json").read_text())

    model = YOLO(cfg["model"])
    extra = {"time": a.hours} if a.hours else {}
    model.train(data=str(data), imgsz=cfg["imgsz"], epochs=cfg["epochs"], batch=cfg["batch"],
                seed=cfg["seed"], deterministic=True, device=cfg["device"], workers=cfg["workers"],
                cache=cfg.get("cache", False), patience=cfg["patience"], close_mosaic=cfg["close_mosaic"],
                project=str(ROOT / "runs"), name=name, **cfg.get("overrides", {}), **extra)
    best = Path(model.trainer.best)
    shutil.copy2(best, out / "best.pt")
    with open(run / "results.csv") as f:
        rows = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(f)]
    record = {"experiment": name, "config": cfg, "environment": env,
              "dataset_version": info["dataset_version"], "epochs_completed": len(rows)}
    (out / "experiment.json").write_text(json.dumps(record, indent=2))
    write_report(record, rows, ROOT / cfg["report"] if "report" in cfg else out / "training_report.md")
    print(f"Best checkpoint: {out / 'best.pt'}")


def write_report(record, rows, path):
    best = max(rows, key=lambda r: 0.1 * float(r["metrics/mAP50(B)"]) + 0.9 * float(r["metrics/mAP50-95(B)"]))
    e, c = record["environment"], record["config"]
    text = f"""# Training report: {record['experiment']}

## Configuration
| Item | Value |
|---|---|
""" + "".join(f"| {k} | {v} |\n" for k, v in c.items() if k != "report") + f"""| dataset version | {record['dataset_version']} |
| epochs completed | {record['epochs_completed']} |

## Environment
| Item | Value |
|---|---|
""" + "".join(f"| {k} | {v} |\n" for k, v in e.items()) + f"""
## Model selection
YOLO11n is the smallest YOLO11 variant: small enough for on-phone inference, with a standard
box-and-score output that needs only confidence filtering and NMS on the phone. It starts from
COCO-pretrained weights because the dataset has few independent scenes.

## Best epoch (validation split, chosen by Ultralytics fitness)
epoch {best['epoch']}: precision {float(best['metrics/precision(B)']):.3f}, recall {float(best['metrics/recall(B)']):.3f}, mAP@0.5 {float(best['metrics/mAP50(B)']):.3f}, mAP@0.5:0.95 {float(best['metrics/mAP50-95(B)']):.3f}

These are validation numbers used for model selection. Held-out test results are in `model_evaluation.md`.

## Reproduce
`python -m training.train --epochs {c['epochs']} --imgsz {c['imgsz']} --batch {c['batch']} --device {c['device']}`
Exact bit-for-bit repetition is not guaranteed across different hardware or library versions.
"""
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
