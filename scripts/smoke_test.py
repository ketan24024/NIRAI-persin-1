"""Load YOLO models and run one inference each on the CPU. Proves the install works, not model quality.

Usage: .venv\\Scripts\\python.exe scripts\\smoke_test.py     (exit 0 only if every step passes)
Writes ai_engine/reports/smoke_test_report.json
  1. COCO-pretrained yolo11n.pt on the sample photo shipped with Ultralytics (must detect something)
  2. the NIRAI interim checkpoint through the project's Predictor on one dataset image (must run)
"""
import json
import sys
import time
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "ai_engine"
sys.path.insert(0, str(ENGINE))


def coco():
    from ultralytics import ASSETS, YOLO
    weights = ENGINE / "yolo11n.pt"
    if not weights.is_file():
        raise FileNotFoundError(f"missing {weights}")
    model = YOLO(str(weights))
    start = time.perf_counter()
    res = model.predict(str(ASSETS / "bus.jpg"), imgsz=416, device="cpu", verbose=False)[0]
    ms = (time.perf_counter() - start) * 1000
    names = [res.names[int(c)] for c in res.boxes.cls]
    if not names:
        raise RuntimeError("no detections on the sample photo")
    return {"detections": names, "first_call_ms": round(ms)}


def nirai():
    import cv2
    from inference.predictor import Predictor
    weights = ENGINE / "runs" / "baseline_v1" / "weights" / "best.pt"
    image = sorted((ENGINE / "tests" / "regression").rglob("*.jpg"))[0]
    predictor = Predictor(weights)
    start = time.perf_counter()
    result = predictor.predict(cv2.imread(str(image)), image.stem)
    ms = (time.perf_counter() - start) * 1000
    return {"image": image.name, "detections": [d["class_name"] for d in result["detections"]],
            "first_call_ms": round(ms)}


def main():
    report, ok = {}, True
    for name, step in (("coco_yolo11n", coco), ("nirai_interim_checkpoint", nirai)):
        try:
            report[name] = {"passed": True, **step()}
        except Exception as e:
            report[name] = {"passed": False, "error": f"{type(e).__name__}: {e}"}
            ok = False
    (ENGINE / "reports" / "smoke_test_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print("RESULT:", "SMOKE TEST PASSED" if ok else "SMOKE TEST FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
