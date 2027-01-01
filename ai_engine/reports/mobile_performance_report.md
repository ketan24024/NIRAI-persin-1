# Mobile performance report

**Status: NOT MEASURED. No Android phone or app runtime was available.** No phone number in this project is real yet.

| Measure | Value | How to measure (with Person 2) |
|---|---|---|
| Phone model / Android version | pending | record |
| Runtime, delegate (CPU/GPU/NNAPI), threads | pending | proposed: LiteRT, CPU 4 threads first, then GPU |
| Model load time | pending | app timing |
| Preprocess / inference / NMS latency (median, p95) | pending | 200 frames after warm-up |
| Sustained FPS over 10 minutes | pending | live stream |
| Peak memory | pending | Android Studio profiler |
| Battery temperature rise over 10 minutes | pending | before/after |
| Parity on regression images | pending | compare with `export/parity_expected.json` |

PC timings in `model_evaluation.md` must not be quoted as phone performance.
