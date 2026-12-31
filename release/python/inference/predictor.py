"""Load a model once and run it on frames.

    p = Predictor("models/baseline_v1/best.pt")
    result = p.predict(bgr_image, frame_id="frame-0001", timestamp_ms=123)

CLI: python -m inference.predictor --model models/baseline_v1/best.pt --image photo.jpg [--save out.jpg]

Supported files: .pt (PyTorch), .onnx (onnxruntime), .tflite (ai-edge-litert or tensorflow).
Errors: ModelLoadError if the model cannot be loaded; InvalidFrameError for an unusable frame.
predict() never returns an empty detection list to hide an error.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from inference.postprocessing import decode, serialize
from inference.preprocessing import InvalidFrameError, preprocess, validate_frame
from training.common import ROOT, class_names, load_yaml


class ModelLoadError(RuntimeError):
    pass


def _torch_backend(path, size):
    import torch
    from ultralytics import YOLO
    model = YOLO(str(path)).model.float().fuse().eval()
    names = [model.names[i] for i in sorted(model.names)]

    def run(x):
        with torch.inference_mode():
            y = model(torch.from_numpy(x))
        return (y[0] if isinstance(y, (list, tuple)) else y).numpy()[0]
    return run, names, size


def _onnx_backend(path, size):
    import ast
    import onnxruntime as ort
    s = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    inp = s.get_inputs()[0]
    meta = s.get_modelmeta().custom_metadata_map
    names = list(ast.literal_eval(meta["names"]).values()) if "names" in meta else None
    fixed = inp.shape[2] if isinstance(inp.shape[2], int) else size
    return (lambda x: s.run(None, {inp.name: x})[0][0]), names, fixed


def _tflite_backend(path, size):
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite import Interpreter
    it = Interpreter(model_path=str(path))
    it.allocate_tensors()
    i, o = it.get_input_details()[0], it.get_output_details()[0]
    if i["dtype"] != np.float32:
        raise ModelLoadError("only float32-input TFLite models are supported")
    shape = list(i["shape"])
    nhwc = shape[-1] == 3
    s = int(shape[1] if nhwc else shape[2])

    def run(x):
        it.set_tensor(i["index"], x.transpose(0, 2, 3, 1) if nhwc else x)
        it.invoke()
        y = it.get_tensor(o["index"])[0].astype(np.float64)
        if y.shape[0] > y.shape[1]:
            y = y.T
        if y[:4].max() <= 2.0:          # Ultralytics TFLite exports normalise boxes to 0..1
            y[:4] *= s
        return y
    return run, None, s


BACKENDS = {".pt": _torch_backend, ".onnx": _onnx_backend, ".tflite": _tflite_backend}


class Predictor:
    def __init__(self, model_path, config=None, names=None):
        cfg = config or load_yaml(ROOT / "configs" / "inference.yaml")
        self.cfg = cfg if isinstance(cfg, dict) else load_yaml(cfg)
        self.names = list(names or class_names())
        for n in self.names:
            t = self.cfg["confidence"].get(n)
            if t is None or not 0 <= t <= 1:
                raise ModelLoadError(f"confidence threshold for '{n}' missing or outside 0..1")
        path = Path(model_path)
        if not path.is_file():
            raise ModelLoadError(f"model not found: {path}")
        if path.suffix not in BACKENDS:
            raise ModelLoadError(f"unsupported model type: {path.suffix}")
        try:
            self._run, model_names, self.input_size = BACKENDS[path.suffix](path, self.cfg["input_size"])
        except ModelLoadError:
            raise
        except Exception as e:
            raise ModelLoadError(f"could not load {path.name}: {e}") from e
        if model_names and model_names != self.names:
            raise ModelLoadError(f"model classes {model_names} != configured classes {self.names}")

    def predict(self, image, frame_id, timestamp_ms=None):
        if not isinstance(frame_id, str) or not frame_id:
            raise InvalidFrameError("frame_id must be a non-empty string")
        if timestamp_ms is not None and (not isinstance(timestamp_ms, int) or isinstance(timestamp_ms, bool)
                                         or timestamp_ms < 0):
            raise InvalidFrameError("timestamp_ms must be a non-negative integer or None")
        validate_frame(image, self.cfg["min_side"], self.cfg["max_side"])
        x, meta = preprocess(image, self.input_size)
        dets = decode(self._run(x), meta, self.names, self.cfg["confidence"],
                      self.cfg["nms_iou"], self.cfg["max_detections"])
        return serialize(frame_id, timestamp_ms, meta, dets)


def main():
    from inference.visualizer import draw
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--save", help="also write a debug image with boxes")
    a = ap.parse_args()
    im = cv2.imread(a.image)
    result = Predictor(a.model).predict(im, Path(a.image).stem)
    print(json.dumps(result, indent=2))
    if a.save:
        cv2.imwrite(a.save, draw(im, result))


if __name__ == "__main__":
    main()
