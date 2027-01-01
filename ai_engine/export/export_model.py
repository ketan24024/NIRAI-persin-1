"""Export a trained checkpoint to mobile formats.

Usage:  python -m export.export_model --model models/X/best.pt --formats onnx tflite ncnn
Output: export/artifacts/<experiment>/  (model files + labels.txt + export_info.json)
TFLite (LiteRT) export works on Linux x86 and macOS only; on Windows use WSL.
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

from training.common import ROOT, class_names, load_yaml

FORMATS = {"onnx": "onnx", "tflite": "litert", "ncnn": "ncnn"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--formats", nargs="+", default=["onnx", "tflite"], choices=list(FORMATS))
    a = ap.parse_args()
    from ultralytics import YOLO
    src = Path(a.model).resolve()
    out = ROOT / "export" / "artifacts" / src.parent.name
    out.mkdir(parents=True, exist_ok=True)
    size = load_yaml(ROOT / "configs" / "inference.yaml")["input_size"]
    status = {}
    for fmt in a.formats:
        with tempfile.TemporaryDirectory() as t:          # export beside a copy, never beside the original
            copy = Path(t) / "best.pt"
            shutil.copy2(src, copy)
            try:
                made = Path(YOLO(str(copy)).export(format=FORMATS[fmt], imgsz=size))
                if made.is_dir() and fmt == "ncnn":
                    dest = out / "ncnn"
                    shutil.copytree(made, dest, dirs_exist_ok=True)
                else:
                    f = made if made.is_file() else next(made.rglob("*.tflite"))
                    dest = out / f"nirai.{f.suffix.lstrip('.')}"
                    shutil.copy2(f, dest)
                status[fmt] = {"ok": True, "file": dest.relative_to(ROOT).as_posix()}
            except Exception as e:                         # record the blocker, keep going
                status[fmt] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    (out / "labels.txt").write_text("\n".join(class_names()) + "\n")
    (out / "export_info.json").write_text(json.dumps({"source": src.parent.name, "input_size": size,
                                                      "formats": status}, indent=2))
    print(json.dumps(status, indent=2))
    raise SystemExit(0 if all(s["ok"] for s in status.values()) else 1)


if __name__ == "__main__":
    main()
