# Known limitations and failure cases

- **Misses about half of weeds** at the shipped thresholds (test recall 0.48; validation 0.39).
- Sometimes marks a crop as weed (6 of 96 test crops). Must not drive extraction without a person confirming.
- Small plants, grass weeds, dark, blurred or over-exposed images are weak.
- Trained and tested only on public photos of sesame; no rover camera, field or staged test.
- Results can change with camera resolution (2 of 11 regression images changed count when enlarged 2x).
- A box is 2D image pixels: no depth, ground position or stem point.
- Labels: some are doubtful or missing, including in the frozen test set, so scores carry that error.
- TFLite input is channels-first (1,3,416,416), unusual on Android.
- PC timings do not predict phone speed.
## Not tested
- **Android device: pending.** **Rover / ESP32-CAM camera: pending.** **Physical robot and field: pending.**
- Nothing here shows that the robot is ready to operate.

## Licensing, undecided
- Ultralytics code and models are AGPL-3.0 unless an Enterprise licence is bought.
- The figshare dataset is listed as CC BY 4.0 but its bundled file says Public Domain.
- The team must decide both before distributing the app, data or model.
