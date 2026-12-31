# Phase 5: final verification and handover

Status 2026-12-28: **software handover prepared; device, camera and field acceptance not done.**

| Phase 5 item | State | Evidence |
|---|---|---|
| Unit and regression tests | done: Windows 101 passed, 0 failed, 0 skipped (2026-12-28) | `TEST_RESULTS.md` |
| Integration and error-handling tests with real models | done on Windows (21 tests, part of the 101) | `tests/test_release_integration.py` |
| Model load and inference tests | done on Windows, 3 formats | `phase4_report.md` |
| Android export verification | PC done on Windows; **Android device pending** | `android_verification.md` |
| Performance | PC done; **phone pending** | `phase4_report.md` |
| Representative field and staged plant images | **pending** (no rover-camera images) | |
| Documentation | done | `docs/ai/` |

## Handover package contents
Trained model, ONNX and TFLite models, Python inference module, class mapping and config, output schema, sample
inputs and expected outputs, setup and usage instructions, evaluation report, test results, integration guides.
Built by `python -m export.build_handover` into `NIRAI/handover/`.

## Verified baseline
Release 0.2.0 is frozen. `manifest.json` SHA-256:
`23991536075adeb983bc985eaeb23f6f173c7fa2068951169a01f769a732a485`.
Any model, threshold or preprocessing change becomes a new release number.

## Remaining to close Phase 5
1. Android parity and timing (Person 2).
2. Rover-camera and staged-plant test set, evaluated without tuning on it (Persons 1 and 3).
3. Schema agreed (Person 4).
4. Label decisions and new data, then retraining if accuracy must improve (current dataset: v2.4).
5. Licence decisions (Ultralytics AGPL-3.0; figshare statement).
