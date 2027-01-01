# NIRAI Person 1 (AI module) status, 2026-12-28

| Phase | State (2026-12-28, after Windows verification) |
|---|---|
| 1 Environment | complete: verified on Windows (Python 3.13.15, pip check clean) |
| 2 Dataset | v2.4 built and verified; label questions open |
| 3 Training and evaluation | 0.2.0 evaluated and retained, no new training; accuracy not good enough for automatic use |
| 4 Inference and Android export | PC verified on Windows (3 formats); **Android device verification pending** |
| 5 Verification and handover | r3 package verified; Windows 101 tests passed; **phone, camera, field and robot tests pending** |

External blockers: Android device checks (Person 2); rover camera images; physical robot tests; detection schema and
threshold agreement (Person 4); Ultralytics AGPL-3.0 and figshare licence decisions.

## Done this round
- Dataset v2: 3448 source images to 555 (387/82/86), no scene across splits.
- Trained `nirai_yolo11n_v2`; test mAP50 0.734. See `docs/ai/model_evaluation.md`.
- Fixed: `predict()` accepted invalid timestamps. Added per-source metrics to evaluation.
- Exported ONNX and TFLite; release in `ai_engine/releases/0.2.0/`.

## Main files changed
`training/{build_combined,verify_combined,evaluate}.py`, `inference/predictor.py`, `export/package_release.py`,
`tests/{test_build_combined,test_predictor}.py`, `configs/{class_mapping,data,inference}.yaml`
(previous versions: `data_v1.yaml`, `inference_v1.yaml`), `data/versions/`, `reports/`, `docs/ai/`.

## Baseline and handover
Release 0.2.0 is frozen. Handover: `handover/`, guide `docs/ai/handover_person2_person4.md`, status `docs/ai/phase5_report.md`.
Latest package: `handover/NIRAI_AI_handover_0.2.0_r4.zip`.

## Remaining
Review labels; collect rover-camera images; physical robot tests; phone parity and latency (Person 2);
agree schema (Person 4); decide licences. No physical robot readiness is claimed. Details: `BLOCKERS.md`, `TEST_RESULTS.md`.

## Attribution
- Crop and weed detection data: R. Dabhi, Kaggle, CC0 1.0.
- Sesame Dataset: Sandip Sonawane, figshare, doi 10.6084/m9.figshare.29965277.v1, used as CC BY 4.0
  (its bundled data.yaml says Public Domain). Modified: deduplicated, regrouped and resplit.

## 2026-12-26 weed improvement cycle
Release 0.3.0 NOT created: no candidate passed the validation bar. Release 0.2.0 stays current. See ai_engine/reports/v3/conclusion.md. 5 suspected label errors await human confirmation.

## 2026-12-27 Dataset v2.2
Built from v2 with six approved exclusions: 549 images (382/81/86), test unchanged. No training or export;
Release 0.2.0 stays current. `agri_0_462` (mirrored copy of image 4) is now excluded. Noted, unchanged: 15 similar pairs
inherited from v2, none across splits. Report: `ai_engine/reports/v2.2/change_report.md`.

## 2026-12-28 Dataset v2.3
v2.2 with one provisional class correction (one training box, crop to weed). No training or export; Release 0.2.0
and the handover package unchanged. Report: `ai_engine/reports/v2.3/change_report.md`.

## 2026-12-28 five-phase completion run
- 1 Environment: package metadata in the Windows .venv consistent (54 packages, pinned versions match). Windows checks run 18:29 IST, all passed.
- 2 Dataset: v2.4 built (546 images); checks pass. Label questions remain open (`docs/ai/final/dataset.md`).
- 3 Model: Release 0.2.0 re-measured on the unchanged test set, same results. No new candidate trained; 0.2.0 retained.
- 4 Inference/export: cloud checks pass, parity on 546/546 images. Android device verification pending (Person 2).
- 5 Handover: documents in `docs/ai/final/`; package `handover/NIRAI_AI_handover_0.2.0_r3.zip`. Phone, camera, field and robot tests not done.

## 2027-01-01 computer-based architecture
Added: inference service (camera receiver, API, WebSocket), video frame extractor, AI Studio, guides.
Release 0.2.0 and datasets unchanged. 135 tests passed in the cloud workspace; Windows run 11:1x passed 135/135
(`ai_engine/reports/ai/setup_log.txt`). Camera tests are simulated. See `ai_engine/reports/ai/md_guide_status.md`.

## 2027-01-01 Dataset v2.5
Label decisions for pairs 5, 8, 11, 15 applied: 543 images (377/80/86), test unchanged, no training.
Report: `ai_engine/reports/v2.5/change_report.md`.
