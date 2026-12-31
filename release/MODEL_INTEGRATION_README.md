# Model integration contract (draft 0.1)

**Status:** runtime NOT yet agreed with Person 2; schema NOT yet agreed with Person 4.

## Files
| File | Use |
|---|---|
| `nirai.tflite` (float32) | Proposed for Android (LiteRT) |
| `nirai.onnx` | Alternative / PC check |
| `labels.txt` | Line number = class id: `crop`, `weed` |
| `config/inference.yaml` | Thresholds, NMS |
| `evidence/parity_expected.json` | Expected output for the images in `tests/regression/images` |

## Phone preprocessing (Person 2 implements)
1. Decode JPEG, apply the camera rotation so the frame is upright.
2. Letterbox to 416x416: keep aspect ratio (bilinear), centre, pad with value 114.
3. Channel order **RGB**; float32 value/255. No mean/std.
4. **Read the input tensor shape from the model** (NCHW `1,3,416,416` or NHWC) and lay out pixels to match.

## Output decoding
- Tensor shape `1 x 6 x N` (transpose if the runtime gives `N x 6`): `cx, cy, w, h, score_crop, score_weed`.
- TFLite boxes may be normalised to 0..1: if all box values are <= 2, multiply by 416. ONNX gives pixels.
- class = larger score; keep if score >= that class's threshold; convert to corners.
- NMS **per class**, IoU 0.45, max 100. No NMS is built into the model.
- Undo letterbox: `(v - pad) / scale`, clip to the frame.

Reference code: `inference/preprocessing.py`, `inference/postprocessing.py`.

## Result (Person 4)
```json
{"frame_id": "frame-0001", "timestamp_ms": 0, "image_width": 1280, "image_height": 720,
 "coordinate_space": "original_image_pixels",
 "detections": [{"class_id": 1, "class_name": "weed", "confidence": 0.94, "bbox_xyxy": [120, 80, 240, 200]}]}
```
(Illustrative values.) `timestamp_ms` may be null. Validator: `inference/schema.py`.
Invalid frames raise an error and produce **no** result.

## Model-behaviour warning
Read `reports/model_evaluation.md` before using detections for any motion. This is a baseline, not field validated.
It must not drive extraction without human supervision.

## Licence
Ultralytics YOLO code and models are AGPL-3.0 unless an Enterprise licence is bought. Decide as a team how
this applies to the app before distributing it.

## Verify on the phone
Run the regression images through the app and compare with `parity_expected.json`
(same count and classes, IoU >= 0.95, confidence within 0.02; JPEG decoder differences may need a small margin).
