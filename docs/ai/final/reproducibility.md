# Reproducibility

Run from `ai_engine/` with the project environment. Versions: requirements.txt, Python 3.13.

| Step | Command |
|---|---|
| Re-check v2.4 | `python -m training.curate_reviewed --source data/processed/v2.3 --out data/processed/v2.4 --review data/versions/v2.4_exclusions.csv --verify` |
| Validate files | `python -m training.validate_dataset data/processed/v2.4` |
| Re-measure 0.2.0 | `python -m training.evaluate --model releases/0.2.0/weights/best.pt --data data/processed/v2.4/data.yaml --split test` |
| Release check | `python -m export.verify_release --release releases/0.2.0` |
| Tests | `python -m pytest -q` |

`training.evaluate` overwrites `reports/model_evaluation.md`, `reports/metrics_<split>.json` and the error gallery;
copy them first. Training used seed 42 on a cloud CPU (`models/*/experiment.json`); a retrain is not expected to
be bit-identical. TFLite export needs Linux or WSL (requirements-export.txt).
