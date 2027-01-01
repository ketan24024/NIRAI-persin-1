# NIRAI AI engine

Dataset → validation → grouped split → YOLO11n training → evaluation → export → parity → release.
Training and development run on the laptop; inference runs on the phone; neither ESP32 runs YOLO.

## Windows setup
Follow `../docs/setup_windows.md`. It keeps the environment, caches and temporary files on D:.
The commands below run from `ai_engine`; where they say `python`, use `& $py`.

## Pipeline
```powershell
# 0. (once) unzip the dataset if data\raw\sesame_cc0 is missing
Expand-Archive data\raw\sesame_cc0.zip data\raw
# 1. check images and labels
python -m training.validate_dataset data/raw/sesame_cc0
# 2. build a grouped, reproducible split (about 10 min) and its statistics
python -m training.prepare_dataset --source sesame_cc0=data/raw/sesame_cc0 --out data/processed/v1
python -m training.dataset_statistics data/processed/v1
# 3. prove the training code runs (synthetic shapes), then train
python -m training.train --smoke-test
python -m training.train --name cpu_v2 --device cpu
# 4. choose thresholds on VALIDATION, then report once on TEST
python -m training.evaluate --model models/cpu_v2/best.pt --sweep --apply
python -m training.evaluate --model models/cpu_v2/best.pt --split test
# 5. compare with the previous release on fixed cases
python -m training.regression --model models/cpu_v2/best.pt
# 6. export (ONNX on Windows; TFLite needs WSL/Linux) and check parity
python -m export.export_model --model models/cpu_v2/best.pt --formats onnx
python -m export.parity_check --reference models/cpu_v2/best.pt --exported export/artifacts/cpu_v2/nirai.onnx
# 7. package (needs both evaluation and parity reports of this model)
python -m export.package_release --experiment cpu_v2 --version 0.2.0
# tests
python -m pytest tests -v
# try one image
python -m inference.predictor --model models/baseline_v1/best.pt --image tests/regression/images/overlap_a.jpg --save out.jpg
```
In WSL/Linux for TFLite: `pip install -r requirements-export.txt`, then `--formats onnx tflite`.

## Modules
| Module | Purpose | Input → output | Errors |
|---|---|---|---|
| `training/validate_dataset.py` | corrupt, size, label, duplicate checks | folder → JSON, exit 1 on problems | lists each bad file |
| `training/dedup.py` | near-duplicate grouping (ORB + affine check) | image paths → group ids | unreadable images are filtered earlier |
| `training/prepare_dataset.py` | class mapping, grouped stratified split | raw folders → `data/processed/<v>`, `data.yaml` | refuses non-empty output and unmapped classes |
| `training/dataset_statistics.py` | counts per split | dataset → `reports/dataset_report.md` | needs `dataset_info.json` |
| `training/train.py` | reproducible training | `configs/train.yaml` → `models/<name>/` | refuses an existing name |
| `training/evaluate.py` | metrics, safety errors, gallery, thresholds | model + split → `reports/` | ModelLoadError |
| `training/regression.py` | fixed cases vs baseline | model → pass/fail | exit 1 if worse |
| `inference/*` | load once, preprocess, decode, NMS, schema, drawing | BGR image + frame_id → dict | ModelLoadError, InvalidFrameError |
| `export/*` | export, parity, release | checkpoint → mobile files | records failures; never overwrites releases |

Dependencies: `requirements.txt`. Known limitations: `reports/model_evaluation.md` and `docs/ai/dataset_selection.md`.
No camera endpoint, hardware value or physical coordinate is assumed anywhere.

## Current dataset and model (2026-12-26)
Dataset v2: `training.build_combined` then `training.verify_combined`. Model: `models/nirai_yolo11n_v2`.
Dataset v2.2 (v2 minus reviewed exclusions): `training.curate_reviewed`; see `docs/ai/dataset_versions.md`.
Status and limits: `../MASTER_STATUS.md`, `../docs/ai/model_evaluation.md`.
