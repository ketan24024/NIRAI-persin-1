# P1-01 baseline audit (2027-01-01)

Against "Person 1: Updated AI & Computer Vision Engineer Guide".

## Reproduced (cloud Linux CPU, current source files from the project folder)
| Check | Result |
|---|---|
| pytest | 101 passed |
| Release 0.2.0 against its manifest; PyTorch, ONNX, TFLite on 11 images | all PASS |
| Dataset v2.4 checksums and file validation | OK; 546 images, 0 errors, 0 exact duplicates |
| Test split (86 images) | crop P 0.856 R 0.760 AP50 0.851; weed P 0.614 R 0.577 AP50 0.618 |
| Same, at shipped thresholds | crop P 0.787 R 0.771; weed P 0.718 R 0.483; 6 of 96 crops had a false weed box |

The Windows run of 2026-12-28 also passed 101 tests. Numbers: `baseline_metrics.json`.

## Version control
The project folder is **not a Git repository**, so there is no branch or commit to cite. The GitHub repository
`ketan24024/NIRAI-persin-1` holds the handover package only (commit 1e895ab, as reported by git on 2026-12-31).
Baseline identity: release manifest SHA-256 23991536075adeb983bc985eaeb23f6f173c7fa2068951169a01f769a732a485.

## Points in the guide to correct
- "Reins v2.4" is Dataset v2.4. The 546 images are all splits: 380 train, 80 validation, 86 test.
- Release 0.2.0 was trained on **v2**, not v2.4. The test split is the same in both.
- Weed 0.614 / 0.577 are threshold-free figures. What runs at the shipped threshold is 0.718 / 0.483.
- The guide expects an NVIDIA GPU; this computer has none.
- Handover documents (r4 and GitHub) still tell Person 2 to run TFLite on the phone. That is superseded.

## Status by guide item
| Item | Exists | Missing |
|---|---|---|
| P1-01 baseline | configs, metrics, tests, checksums | Git history |
| P1-02 dataset | annotation guide, manifests, versions, leakage checks | second-person spot check; capture date, session, camera and species per image; open label questions |
| P1-03 field data | nothing | ESP32-CAM footage, frame extractor, protocol |
| P1-04 experiments | train.py, E1/E2/E4 records, confusion matrix, PR curves | field-condition results; no candidate beat the baseline |
| P1-05 AI Studio | nothing | all six pages |
| P1-06 inference service | reusable predictor: loads once, validates frames, pixel xyxy | receiver, latest-frame queue, FastAPI, WebSocket, model_version in results |
| P1-07 integration | draft 0.1 schema | agreement with Persons 2, 3, 4; camera stream contract |
| P1-08 performance | per-frame latency, model load time | camera FPS, end-to-end delay, RAM, disconnect behaviour |

## Other findings
- `docs/setup_windows.md` and `reports/environment_report.json` contain absolute local paths, which the guide forbids.
- `export/artifacts/_trial` holds a trial file with a cloud path inside. Not part of any release.

## Proposed plan (needs approval; no code changed yet)
1. Put the project under Git (models and data ignored) and tag the baseline.
2. Draft result schema 0.2 (adds model_version) for Persons 2 and 4. The 0.1 validator rejects extra fields.
3. Inference service: latest-frame queue, FastAPI, WebSocket, tested with saved images and recorded video.
   Suggested ahead of AI Studio because teammates depend on it (the guide lists AI Studio first).
4. AI Studio in Streamlit, page by page.
5. Frame extractor and field collection protocol; collect footage once Person 3 has the stream.

New packages for steps 3 and 4: fastapi, uvicorn, streamlit (not installed yet).
