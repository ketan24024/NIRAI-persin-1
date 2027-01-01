# AI release checklist: 0.2.0

Status 2026-12-28: **ready to hand over for integration. Not accepted for field or autonomous use.**

## Done
- [x] Release 0.2.0 frozen; 39 files match `manifest.json` (SHA-256 `23991536075a...a485`)
- [x] Models: PyTorch, ONNX, TFLite; labels, class mapping, thresholds
- [x] Windows (2026-12-28): 101 tests passed, 0 failed, 0 skipped; verification of all 3 formats passed
- [x] Python inference module, output schema, sample inputs and expected output
- [x] Setup, inference, integration, Android-check and handover documents
- [x] Evaluation report, test results, attribution
- [x] Handover zip manifest verified; no datasets or temporary files in it

## Not done
| Remaining work | Owner | Done when |
|---|---|---|
| Android parity check | Person 2 | 11 sample images match within the limits in `android_verification.md` |
| Phone load time and latency; camera input size on the real camera | Person 2 (with 3) | figures recorded |
| Agree result schema, crop offset and target policy inputs | Persons 4, 2, 1 | version 1.0 of the contract |
| Rover-camera, staged and field plant test set | Persons 1, 3 | evaluated without tuning on it |
| Physical robot test with human confirmation | team | recorded separately from software tests |
| Label review (`decisions.csv`) | Person 1 | decisions filled in and checked |
| Improve weed recall (test 0.48): new images, label review, retrain | Person 1 | new release number |
| Licence decisions: AGPL-3.0, Figshare CC BY vs Public Domain | team | decided before distribution |
