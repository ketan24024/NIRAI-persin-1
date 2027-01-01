# API and output contract (draft 0.1, not yet agreed with Person 4)

```python
p = Predictor("releases/0.2.0/weights/best.pt")          # load once
result = p.predict(bgr_image, frame_id="f1", timestamp_ms=None)
```

Schema: `ai_engine/contract/detection_result.schema.json`. Samples (input .jpg and its real output .json):
`ai_engine/contract/samples/`. The schema cannot express `x1 < x2 <= width`; `inference/schema.py` checks it.

## Errors
| Situation | Raised | Caller must |
|---|---|---|
| Model missing, unsupported, wrong classes, bad thresholds | ModelLoadError | stop; do not run |
| Frame not uint8 H x W x 3, or a side outside 64..8192 | InvalidFrameError | treat the frame as UNKNOWN |
| Empty frame_id, negative or non-integer timestamp | InvalidFrameError | fix the call |

An empty `detections` list means the model ran and reported nothing. It does not mean there are no plants.

## Phone check
Save the phone's detections for the 11 regression images as `{"file.jpg": [detections]}`, then run
`python -m export.check_phone_output phone_output.json` (from ai_engine/).
In the handover ZIP (PowerShell, from the unzipped folder):
`$env:PYTHONPATH="release/python;tools"; python -m export.check_phone_output phone_output.json --expected release/evidence/parity_expected.json`
