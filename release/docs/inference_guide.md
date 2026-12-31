# Inference guide (Python)

Run from `ai_engine/` with the project environment (`..\.venv`). See `docs/setup_windows.md`.

## Command line
```powershell
& ..\.venv\Scripts\python.exe -m inference.predictor --model models\nirai_yolo11n_v2\best.pt --image photo.jpg --save out.jpg
```

## From code
```python
from inference.predictor import Predictor
from inference.schema import validate_result
p = Predictor("models/nirai_yolo11n_v2/best.pt")        # load once, reuse
result = p.predict(bgr_image, frame_id="frame-0001", timestamp_ms=None)
validate_result(result)
```

| Item | Rule |
|---|---|
| Image | NumPy `uint8`, BGR, 3 channels, each side within `min_side`..`max_side` (`configs/inference.yaml`) |
| `frame_id` | non-empty string |
| `timestamp_ms` | `None` or a non-negative integer |
| Model files | `.pt`, `.onnx`, `.tflite` (the last needs `ai-edge-litert` or TensorFlow; not installed on Windows) |

## Errors
`ModelLoadError`: missing file, unsupported type, wrong classes, bad thresholds.
`InvalidFrameError`: unusable image, frame id or timestamp. No result is produced, so an error is never
mistaken for "no plants".

## Output
Boxes are `[x1, y1, x2, y2]` in pixels of the image passed in. They are **not** ground coordinates.
