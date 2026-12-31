# Integration guide (Persons 2, 3, 4)

The technical contract (preprocessing, tensor layout, decoding, JSON fields) is
`ai_engine/MODEL_INTEGRATION_README.md`. It is not repeated here. Status: draft, not yet agreed by the team.

| Person | Takes | Must do |
|---|---|---|
| 2 (app) | `.tflite`, `labels.txt`, thresholds, `parity_expected.json` | Implement preprocessing and NMS as specified; compare phone output with the expected file; measure phone latency |
| 3 (ESP32) | nothing from the AI module | The model runs on the phone, not on an ESP32 |
| 4 (navigation, targeting) | the detection JSON and `inference/schema.py` | Decide the target policy; convert pixels to ground positions with their own calibration |

## What detections do not provide
- A 2D box has no depth, scale or ground position. Camera height, tilt, intrinsics and mounting are unknown,
  so no pixel-to-ground conversion is supplied (see `localization_support.md`).
- The box centre is not necessarily the stem or root position.
- Confidence is a model score, not a probability that acting is safe.

## Safety
The model has not been tested with the rover camera or in the field. Do not let detections trigger extraction
without a person confirming. See `model_evaluation.md` for how often a crop is predicted as weed.
