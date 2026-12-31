# NIRAI AI module: test results (updated 2026-12-28)

Latest Windows result: 101 passed, 0 failed, 0 skipped (2026-12-28, last section). Earlier sections are history.

## 1. Tested on the Windows laptop
Windows 11 (10.0.26300), Intel Family 6 Model 154, Python 3.13.15, torch 2.16.0, onnxruntime 1.32.0,
ai-edge-litert 2.5.0, CPU only. Release 0.2.0.

| Test | Result |
|---|---|
| pytest, expanded suite, includes 21 real-model integration tests (run by Person 1, 2026-12-26) | **83 passed in 19.02 seconds** |
| pytest, earlier suite (run by Person 1, 2026-12-26) | 58 passed in 13.97 seconds |
| `python -m export.verify_release`, 2026-12-26 10:46 | **all checks passed** |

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

Median times include preprocessing and NMS, 50 frames after warm-up. TFLite was much slower than ONNX in this
Python runtime; the cause was not investigated. These times do not predict phone speed.

## 2. Tested in the cloud or laptop Linux VM only
| Test | Type | Where | Result |
|---|---|---|---|
| pytest, current suite (includes 21 real-model integration tests) | automated software | cloud Linux | 83 passed |
| Bad-timestamp tests before the fix | automated software | cloud Linux | 4 failed, then passed after the fix |
| Dataset v2 build and 7 checks | data verification | laptop Linux VM | all PASS |
| Second-pass scene leakage (before fix) | data verification | cloud | 2 pairs crossing splits; fixed and rebuilt |
| Test-set evaluation | model accuracy, public images | cloud CPU | mAP50 0.734, mAP50-95 0.520 |
| Resolution study | simulation | cloud CPU | `ai_engine/reports/phase4/resolution_study.md` |

## 3. Pending: Android
Parity with `parity_expected.json`, load time, latency, camera-to-input pipeline. Nothing run on any device.

## 4. Pending: physical camera, field, robot
Rover or ESP32-CAM images, staged plants, field plants, lighting and motion, the physical robot. Nothing run.

## Improvement cycle 2026-12-26 (after Release 0.2.0; no new release)
| Test | Type | Where | Result |
|---|---|---|---|
| pytest, suite including the new `test_curate_dataset.py` | automated software | cloud Linux | 84 passed |
| pytest, same suite | automated software | Windows laptop | not run then; covered by the 2026-12-28 run |
| Release 0.2.0 files against manifest (39 files), handover r2 checksum | file integrity | laptop Linux VM | unchanged |

The earlier Windows result (83 passed) predates the new test and `training/train.py` change.

## 2026-12-28 (cloud Linux, not Windows)
| Test | Result |
|---|---|
| pytest, full suite with 3 new phone-check tests | 101 passed |
| export.verify_release 0.2.0 (hashes, PyTorch/ONNX/TFLite, coordinate mapping) | all PASS on 11 images |
| Parity on all dataset v2.4 images | ONNX 546/546, TFLite 546/546 |
| Release 0.2.0 on test split (86 images) | mAP50 0.734; weed P 0.718 / R 0.483 at shipped thresholds |
| Dataset v2.4 build checks (laptop Linux VM) | 11/11 PASS |
| Same suite and checks on Windows .venv | done, see below |

## 2026-12-28 Windows laptop (`ai_engine/reports/final/windows_verification.txt`, 18:29 IST)
| Test | Result |
|---|---|
| pip check | no broken requirements |
| pytest | 101 passed, 0 failed, 0 skipped, 18.48 s |
| export.verify_release 0.2.0 | all PASS; parity ONNX 97/97, TFLite 97/97; shipped expected output 11/11 |
| training.validate_dataset v2.4 | 546 images, 0 errors, 0 missing or empty labels, 0 exact duplicates; boxes 748 / 430 |
| Median / p95 ms | PyTorch 46.6 / 50.8, ONNX 17.7 / 19.9, TFLite 78.7 / 85.5 |

Android, camera, field and robot: not run.
