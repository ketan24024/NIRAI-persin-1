"""Run the inference service (from ai_engine/).

  python -m api --source http://<camera address>/<stream path>      # MJPEG; --mode snapshot for still JPEGs
  python -m api --source path\\to\\video.mp4                          # recorded video or image folder

Listens on 127.0.0.1 only. Use --host 0.0.0.0 to let a phone on the same Wi-Fi connect; there is no
authentication, so do that only on a network you trust.
"""
import argparse
from pathlib import Path

import uvicorn

from ai_studio.core import approved_model, model_version
from api.app import create_app
from camera_service.pipeline import CameraPipeline
from camera_service.sources import open_source
from inference.predictor import Predictor


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--mode", choices=["mjpeg", "snapshot"], default="mjpeg")
    ap.add_argument("--model", help="default: the approved model (Release 0.2.0 unless changed in AI Studio)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--fps", type=float, default=10, help="pacing for files and snapshot polling")
    ap.add_argument("--stale-after", type=float, default=2.0)
    a = ap.parse_args()
    path = Path(a.model) if a.model else approved_model()
    predictor = Predictor(path)
    live = a.source.startswith(("http://", "https://"))
    version = model_version(path)
    pipeline = CameraPipeline(predictor, lambda: open_source(a.source, a.mode, a.fps), version,
                              live=live, stale_after=a.stale_after)
    info = {"model_version": version, "file": path.name, "classes": predictor.names,
            "input_size": predictor.input_size, "confidence": predictor.cfg["confidence"],
            "nms_iou": predictor.cfg["nms_iou"], "schema_version": "0.2-draft"}
    uvicorn.run(create_app(pipeline, info), host=a.host, port=a.port)


if __name__ == "__main__":
    main()
