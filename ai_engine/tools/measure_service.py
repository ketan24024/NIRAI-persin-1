"""Measure the inference service pipeline on this computer with a SIMULATED camera.

  python -m tools.measure_service --images data/processed/v2.4/images/test --seconds 30
Times cover receive (in memory) to result. They exclude the camera, Wi-Fi and screen.
"""
import argparse
import itertools
import json
import os
import platform
import time
from pathlib import Path

import psutil

from ai_studio.core import approved_model, model_version
from camera_service.pipeline import CameraPipeline
from camera_service.sources import decode
from training.common import ROOT, list_images


def measure(predictor, source_factory, out, live=True, seconds=30, startup_s=None):
    pipeline = CameraPipeline(predictor, source_factory, "measurement", live=live)
    process = psutil.Process()
    process.cpu_percent()
    start = time.monotonic()
    pipeline.start()
    while time.monotonic() - start < seconds and pipeline.state not in ("finished", "failed"):
        time.sleep(0.05)
    elapsed = time.monotonic() - start
    cpu, ram = process.cpu_percent(), process.memory_info().rss / 2**20
    pipeline.stop()
    stats = pipeline.stats()
    result = {"source": "SIMULATED (saved images), not a camera", **stats,
              "inference_fps": round(stats["processed"] / elapsed, 1), "duration_s": round(elapsed, 1),
              "model_load_s": startup_s, "process_cpu_percent_of_one_core": round(cpu),
              "process_ram_mb": round(ram), "gpu": "none used",
              "system": {"platform": platform.platform(), "cpu_count": os.cpu_count(),
                         "ram_gb": round(psutil.virtual_memory().total / 2**30, 1)}}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", default=str(ROOT / "data" / "processed" / "v2.4" / "images" / "test"))
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--out", default=str(ROOT / "reports" / "ai" / "service_performance.json"))
    a = ap.parse_args()
    t = time.monotonic()
    from inference.predictor import Predictor
    predictor = Predictor(approved_model())
    load = round(time.monotonic() - t, 1)
    frames = [p.read_bytes() for p in list_images(a.images)]
    if not frames:
        raise SystemExit("no images found")

    def source():
        for data in itertools.cycle(frames):
            yield decode(data)
            time.sleep(1 / a.fps)

    result = measure(predictor, source, a.out, seconds=a.seconds, startup_s=load)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
