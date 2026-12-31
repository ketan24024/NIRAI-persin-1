# Windows setup, CPU only (Person 1)

Laptop: Intel i7-12700H, 15.7 GB RAM, Intel Iris Xe (no NVIDIA GPU, so no CUDA). Everything runs on the CPU.

Paste these into **PowerShell**, one line at a time, and stop at the first error. No script files are run
by PowerShell and no system or security setting is changed. Verified on the laptop on 2026-12-22 (see `ai/phase1_report.md`).

## A. Every new PowerShell window: keep temp files and caches on D:
These settings last only for that window.
```powershell
cd D:\PROJECTS\cmr\NIRAI
$c = "D:\PROJECTS\cmr\cache"
New-Item -ItemType Directory -Force "$c\tmp","$c\pip","$c\torch","$c\ultralytics","$c\matplotlib" | Out-Null
$env:TEMP = "$c\tmp"; $env:TMP = "$c\tmp"
$env:PIP_CACHE_DIR = "$c\pip"
$env:TORCH_HOME = "$c\torch"
$env:YOLO_CONFIG_DIR = "$c\ultralytics"
$env:MPLCONFIGDIR = "$c\matplotlib"
$env:PYTHONNOUSERSITE = "1"
$env:YOLO_AUTOINSTALL = "false"   # stop Ultralytics installing packages by itself
$py = "D:\PROJECTS\cmr\NIRAI\.venv\Scripts\python.exe"
```

## B. Check Python before installing
```powershell
py -0p
py -3.13 -c "import sys, platform; print(sys.version); print(platform.architecture()[0])"
```
Expect a `3.13.x` version and `64bit`. Use 3.13: the pinned NumPy needs 3.12 or newer, so 3.10 will not work,
and this set of versions has not been checked on 3.14.

## C. Create the environment and install (once)
```powershell
py -3.13 -m venv D:\PROJECTS\cmr\NIRAI\.venv
& $py -m pip install --upgrade pip
& $py -m pip install -r ai_engine\requirements.txt
```
On Windows the standard `torch` package is the CPU build. Do not add a CUDA index URL.

## D. Verify
```powershell
& $py scripts\check_env.py
& $py scripts\smoke_test.py
cd ai_engine
& $py -m pytest tests -q -p no:cacheprovider
& ..\.venv\Scripts\python.exe -m training.train --smoke-test
cd ..
```
Expected, in order:
1. `"cuda_build": null`, `"paths_on_c": []`, `RESULT: CPU READY`
2. `RESULT: SMOKE TEST PASSED`
3. `47 passed, 1 skipped`
4. `SMOKE TEST PASSED (synthetic shapes; this is NOT a trained weed model).`

## Memory
Defaults in `ai_engine/configs/train.yaml`: CPU, image size 416, batch 8, workers 0, no image caching.
If memory runs short, close the browser and other apps first, then use `--batch 4`.

## If something fails
| Message | Meaning |
|---|---|
| `paths_on_c` not empty | Section A was not run in this window |
| `No module named ...` | Run section C again and read its first error |
| `paging file is too small` | Windows needs more virtual memory; C: is nearly full |
| `No space left on device` | Check free space on D: and that section A was run |
