# Environment audit (2027-01-01)

Computer used for Person 1's work. Source: `reports/environment_report.json` (recorded at Phase 1) and the
2026-12-28 Windows verification log. `scripts/audit_windows.bat` re-records these values.

| Item | Value |
|---|---|
| OS | Windows 11 (10.0.26300) |
| CPU | Intel Family 6 Model 154, 20 logical processors |
| RAM | 15.7 GB (2.4 GB free when first recorded) |
| Free disk | 231.5 GB when first recorded |
| GPU | no NVIDIA GPU; torch is the CPU build, no CUDA |
| Python / PyTorch / Ultralytics / OpenCV | 3.13.15 / 2.16.0+cpu / 8.4.253 / 5.1.0 |
| Image inference smoke test | passed (ONNX, two sample images, 2026-12-31) |

Measured per frame with preprocessing and NMS (2026-12-28): PyTorch 46.6 ms, ONNX 17.7 ms, TFLite 78.7 ms.
This is not a camera-to-result measurement. Training on this computer would be CPU only.
