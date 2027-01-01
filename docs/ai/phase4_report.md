# Phase 4: inference and export verification

Run date 2026-12-26. Release `0.2.0` (model `nirai_yolo11n_v2`). No retraining; dataset unchanged.

## Windows unit tests (run by Person 1 on the laptop)
**58 passed in 13.97 seconds.** These tests use mocks for the model and do not run the release models.
Tests for the release check and real-model integration tests were added afterwards.

**Expanded suite, run by Person 1 on the Windows laptop: 83 passed in 19.02 seconds** (2026-12-26). It includes
21 integration tests that load the release models.

## Release files (checked on the laptop, Linux VM)
39 files listed in `manifest.json`: all hashes match, none extra. The three model files are byte-identical to the
training and export outputs.

| File | Bytes | SHA-256 |
|---|---|---|
| `weights/best.pt` | 5480474 | `4d8de6a8807df006b673963249ce880ced4f1aa1416dec85bc94b73626c9162b` |
| `mobile/nirai.onnx` | 10567192 | `1fa6a8498af4410227d9ee2e26c858852a4f275a276efd0238891140310e38fc` |
| `mobile/nirai.tflite` | 10618538 | `a0ca11537335df24238e453f16fb18bf747d1df15052ec759d193b1c44675694` |

## Format verification (`python -m export.verify_release`)
### Cloud Linux, 2 CPU cores: all checks passed
| Check (PyTorch, ONNX, TFLite) | Result |
|---|---|
| Inference on 97 images (11 fixed + 86 test); boxes inside image; class id matches name; confidence >= threshold | pass |
| Boxes map back to frame pixels (exact 2x and trimmed-padding inputs) | worst IoU 0.995 |
| ONNX and TFLite vs PyTorch, 97 images | 97/97; IoU 1.000; confidence difference <= 0.0001 |
| Each format vs shipped expected output, 11 images | 11/11; identical |

| Format | Size MB | Median ms | 95th percentile ms |
|---|---|---|---|
| PyTorch | 5.48 | 28.0 | 29.0 |
| ONNX | 10.57 | 25.0 | 25.8 |
| TFLite | 10.62 | 32.5 | 39.9 |

Cloud speeds say nothing about the laptop or a phone.

A first version of the mapping check enlarged images with bilinear smoothing and failed, because that changes
the pixels the model sees. It was replaced by inputs that reach the model identical. The effect is real and
is reported as resolution sensitivity: 2 of 11 images change detection count when enlarged 2x.

### Windows laptop: all checks passed (2026-12-26 10:46)
Windows 11 (10.0.26300), Python 3.13.15, CPU only, ai-edge-litert 2.5.0. Full report:
`ai_engine/reports/phase4/verification_windows.md`.

| Check | Result |
|---|---|
| release files match manifest.json | PASS |
| pytorch: inference, boxes, classes, confidence (97 images) | PASS |
| pytorch: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| onnx: inference, boxes, classes, confidence (97 images) | PASS |
| onnx: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| tflite: inference, boxes, classes, confidence (97 images) | PASS |
| tflite: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| onnx vs pytorch | PASS 97/97 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| tflite vs pytorch | PASS 97/97 images; worst IoU 1.000, worst confidence difference 0.0001 (over matching images) |
| pytorch vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| onnx vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| tflite vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |

| Format | Size MB | Load s | Median ms | 95th percentile ms |
|---|---|---|---|---|
| pytorch | 5.48 | 1.99 | 40.8 | 46.8 |
| onnx | 10.57 | 0.23 | 17.9 | 20.1 |
| tflite | 10.62 | 1.45 | 76.7 | 86.4 |

TFLite was about 4 times slower than ONNX here (76.7 vs 17.9 ms); not investigated.

## Flagged annotations
Gallery: `ai_engine/reports/v2/flag_review/index.html`; procedure in `annotation_review.md`. 35 flags plus test
image 11; 8 marked "check first". No label was changed and the 7 dataset checks still pass.

## Android
Instructions: `android_verification.md`. Not yet run on a device.

## Resolution sensitivity
Cause: detections close to their threshold, mostly in small or crowded scenes, appear or disappear when the
resampling changes. Against labels (`resolution_study.md`): square inputs from 416 to 1280 px are similar,
320 px loses crop recall, area filtering brings no gain, an uncropped 4:3 frame gave mixed results.
**Recommendation (not applied to the release):** capture 800x600, crop the centre 600x600, bilinear to 416.
Model preprocessing stays as released. To be confirmed with the real camera.

## Phase 4 requirements
| Requirement | State |
|---|---|
| Load efficiently, accept images, return class, confidence, box | done, verified on Windows |
| Validate inputs and errors, consistent documented output | done, verified on Windows with the release models |
| Export Android format | done (TFLite) |
| Compatibility | PC verified; **Android gap** |
| Compare Python and Android runtime predictions | **gap: needs a device** |
| Inference time and model size | PC measured; **phone gap** |
| No Flutter code; 2D boxes are not ground positions | respected and documented |
