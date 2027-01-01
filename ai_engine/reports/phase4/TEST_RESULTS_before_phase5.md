# NIRAI AI module: test results (2026-12-26)

| Test | Type | Where | Result |
|---|---|---|---|
| pytest, Windows verification (reported by Person 1, 2026-12-26) | automated software, mocks for the model | Windows laptop | **58 passed in 13.97 seconds** |
| pytest with 4 release-check tests added | automated software | cloud Linux | 62 passed |
| Release 0.2.0 manifest (39 files) | file integrity | laptop (Linux VM) | all hashes match |
| Release inference, 3 formats, 97 images | model, PC only | cloud Linux | all checks pass (`docs/ai/phase4_report.md`) |
| Release inference, 3 formats | model | Windows laptop | **PENDING** |
| pytest (`ai_engine/tests`), Phase 3 run | automated software, mocks for the model | cloud Linux | 58 passed |
| Bad-timestamp tests before the fix | automated software | cloud Linux | 4 failed, then passed after the fix |
| Dataset v2 build and 7 checks | data verification | laptop (Linux VM) | all PASS |
| Second-pass scene leakage (before fix) | data verification | cloud | 2 pairs crossing splits; fixed and rebuilt |
| Test-set evaluation | model, public images | cloud CPU | mAP50 0.734, mAP50-95 0.520 |
| ONNX parity (11 fixed images, 41 detections) | export, PC only | cloud | 11/11 PASS |
| TFLite parity (same images) | export, PC only | cloud | 11/11 PASS |
| Regression baseline | recorded for this model | cloud | recorded; nothing earlier to compare with |
| Latency, `.pt` | PC benchmark | cloud, 2 cores | median 31.4 ms per frame |

**Not tested:** the release models under Windows; any Android device; the rover camera; field or staged
plants; the physical robot. The regression images are fixtures, not independent evaluation data.
