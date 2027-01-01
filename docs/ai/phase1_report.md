# Phase 1: requirements and environment (2026-12-22)

## Status: COMPLETE (environment verified on the Windows laptop, 2026-12-22)
Still open, outside the environment setup: Persons 2 and 4 have not reviewed the requirements.

## Decisions
- Project: `D:\PROJECTS\cmr\NIRAI`; virtual environment `NIRAI\.venv`; caches in `D:\PROJECTS\cmr\cache`
- Python 3.13 (64-bit); demo crop: sesame
- **CPU only.** The laptop has Intel Iris Xe graphics and no NVIDIA GPU. The earlier CUDA setup is withdrawn.

## Hardware (reported by Person 1)
Intel i7-12700H (14 cores), 15.7 GB RAM, Intel Iris Xe.

## Changes for CPU
- `configs/train.yaml`: device cpu, batch 8 (was 16), workers 0 (was 2), cache false
- `training/train.py`: passes the cache setting through
- `scripts/check_env.py`: now checks the CPU; `scripts/smoke_test.py`: new
- `requirements.txt` versions unchanged; comment updated. Inference already ran on CPU.
- Originals of replaced files: `D:\PROJECTS\cmr\_backup_phase1_gpu\`

## Actual results (Linux cloud workspace, 2 CPU cores, GPU hidden; NOT the laptop)
The cloud environment has the CUDA build of torch 2.16.0; the PyTorch CPU index was blocked there.

| Check | Result |
|---|---|
| Windows dependency resolution, Python 3.13 (`uv pip compile`) | resolved |
| Windows torch 2.16.0 and torchvision 0.29.2 wheels from PyPI | downloaded (torch 132 MB, CPU build) |
| `check_env.py` | CPU READY |
| `smoke_test.py`: COCO yolo11n on sample photo | passed (1 bus, 4 people) |
| `smoke_test.py`: interim NIRAI checkpoint | passed (ran; says nothing about accuracy) |
| Test suite | 47 passed, 1 skipped (no regression baseline yet) |
| `training.train --smoke-test` (synthetic) | passed |
| One real epoch, batch 8, 416 px (memory check, scratch copy) | peak 1.97 GB, 152 s |

`nvidia-ml-py` is installed as an Ultralytics dependency. It is a GPU monitoring library, not CUDA.

## Windows laptop results (2026-12-22)
Windows 11, i7-12700H (20 logical cores, 14 torch threads), 15.7 GB RAM, project and caches on D:.

| Step | Result | Source |
|---|---|---|
| Python | 3.13.15 | reported by Person 1 |
| Install | PyTorch 2.16.0+cpu, torchvision 0.29.2+cpu, no CUDA build | `reports/environment_report.json` |
| `check_env.py` | CPU READY, nothing on C: | reported; `reports/environment_report.json` |
| `smoke_test.py`: COCO yolo11n | passed (1 bus, 4 people; first call 136 ms) | reported; `reports/smoke_test_report.json` |
| `smoke_test.py`: interim NIRAI checkpoint | passed (ran; says nothing about accuracy) | `reports/smoke_test_report.json` |
| Tests | 47 passed, 1 skipped | reported by Person 1 |
| Training smoke test | PASSED | reported by Person 1 |

**The training smoke test used synthetic coloured shapes. It proves the training code runs. It is not a
trained weed model and gives no measure of accuracy.**

Training smoke-test command, run from `D:\PROJECTS\cmr\NIRAI\ai_engine`:
```powershell
& ..\.venv\Scripts\python.exe -m training.train --smoke-test
```

Only 2.4 GB of RAM was free when `check_env.py` ran. The cloud memory check of one real epoch peaked at
about 2 GB, so close other applications before Phase 3 training.

## Carry-over notes for Phase 3
- `runs/baseline_v1/args.yaml` and `models/*/data.resolved.yaml` contain Linux paths; do not resume without fixing.
  The checkpoint also stores batch 16.
- Training stopped after 18 epochs; `runs/baseline_v1/weights/best.pt` is the surviving checkpoint.
- Reports and `export/parity_expected.json` come from an interim model on validation data. Not final results.

## Checklist
- [x] Files copied and verified (2,127 files, SHA-256, `docs/transfer_sha256.txt` as copied)
- [x] CPU configuration, check scripts and setup steps written
- [x] Python confirmed, environment installed on the laptop
- [x] `check_env.py` and `smoke_test.py` pass on the laptop
- [x] Tests pass on the laptop (47 passed, 1 skipped: no regression baseline yet)
- [x] Training smoke test passes on the laptop (synthetic data)
- [ ] Persons 2 and 4 have reviewed the requirements
