# AI module handover: Person 2 (app) and Person 4 (navigation, targeting)

Release **0.2.0**, model `nirai_yolo11n_v2`. Person 1 delivers detection only. No app, firmware, navigation or
targeting code is included.

## Start here
| Folder in the zip | Contents |
|---|---|
| `release/` | frozen release 0.2.0: models, config, labels, Python inference code, 11 sample images, expected output |
| `documents/` | current documents. Where they differ from `release/docs/`, these are right |
| `contract/` | output JSON schema and three sample inputs with their outputs |
| `tools/` | `check_phone_output`, the phone parity check (see `documents/final/api_contract.md`) |
| `dataset/` | dataset records (manifests, checksums, change lists); no dataset images |

To try it on a PC (Python 3.13), from `release/python/`:
```powershell
python -m pip install -r requirements.txt ai-edge-litert==2.5.0
python -m inference.predictor --model ..\mobile\nirai.onnx --image tests\regression\images\overlap_a.jpg
```
(`setup_windows.md` describes the full project environment, not this package. `ai-edge-litert` is only needed for TFLite.)

## Know this first
- It finds about **half the weeds** (test recall 0.48 at the operating thresholds) and sometimes marks a crop as
  weed (6 of 96 test crops). **Do not extract without a person confirming each target.**
- Verified on Windows with public dataset images (2026-12-28: 101 tests passed, release checks passed). **Not verified on Android, with the rover camera, or in a field.**
- The result schema is draft 0.1 and needs your agreement.

## Person 2
| Need | Where (in `release/`) |
|---|---|
| Model | `mobile/nirai.tflite` (float32, 10.6 MB) |
| Classes | `labels.txt`: 0 `crop`, 1 `weed` |
| Thresholds | `config/inference.yaml`: crop 0.40, weed 0.55, NMS IoU 0.45 per class, max 100 |
| Input tensor | `1 x 3 x 416 x 416`, **channels first**, RGB, value/255 |
| Output tensor | `1 x 6 x 3549`: cx, cy, w, h (0..1, multiply by 416), score_crop, score_weed |
| Preprocessing and decoding | `MODEL_INTEGRATION_README.md`, reference code in `python/inference/` |
| Acceptance check | `documents/android_verification.md` |

### Proposed camera input (to confirm on the real camera)
1. Capture 4:3 at **800 x 600** (SVGA) or larger.
2. Make it upright, then **crop the centre square** (600 x 600).
3. Resize to 416 x 416 with bilinear filtering. Keep this fixed.

Why: the training photos are square. In a simulation, square inputs of 416 to 1280 px gave similar results,
320 px lost crop detections, and area filtering did not help (`resolution_study.md`). SVGA itself and the ESP32-CAM
sensor were not tested. The centre crop drops a quarter of the width; if the rover needs that view, raise it.

## Person 4
Result per frame (values illustrative):
```json
{"frame_id": "frame-0001", "timestamp_ms": 0, "image_width": 600, "image_height": 600,
 "coordinate_space": "original_image_pixels",
 "detections": [{"class_id": 1, "class_name": "weed", "confidence": 0.71, "bbox_xyxy": [120, 80, 240, 200]}]}
```
- Coordinates are pixels of the image given to the model. With the centre crop, that is the **cropped** frame;
  agree with Person 2 whether to report that or add the crop offset (100 px for 800 x 600).
- An empty list means nothing passed the thresholds. It does **not** mean there are no weeds.
- An invalid frame raises an error and gives no result: treat it as unknown.
- A 2D box gives no depth or ground position. You need your own camera calibration.
- Confidence is a model score, not a safety probability. Target policy, including keeping clear of any crop
  box, is yours to define.
- Check results with `release/python/inference/schema.py`.

## Please send back
Person 2: phone model, parity results, timing, chosen capture size. Person 4: schema changes, what a target needs.

## Licences
The model was trained partly on CC BY 4.0 data and uses Ultralytics (AGPL-3.0). Read `attribution.md` before
publishing or shipping anything. **Both licence questions are still undecided** (`documents/BLOCKERS.md`).
