# AI architecture

```
camera frame (BGR uint8) -> validate -> letterbox 416 (pad 114) -> RGB, /255, 1x3x416x416
  -> YOLO11n (2,597,294 parameters, 6.4 GFLOPs) -> 1x6x3549 [cx,cy,w,h,score_crop,score_weed]
  -> per-class threshold (crop 0.40, weed 0.55) -> per-class NMS 0.45, max 100
  -> boxes mapped back to frame pixels -> detection result (JSON)
```

| Part | File (ai_engine/) |
|---|---|
| Preprocessing | inference/preprocessing.py |
| Decoding and NMS | inference/postprocessing.py |
| Predictor (.pt, .onnx, .tflite) | inference/predictor.py |
| Result validator | inference/schema.py, contract/detection_result.schema.json |
| Dataset tools, training, evaluation | training/ |
| Export, release checks, packaging | export/ |

Ownership: this module ends at the detection result. The app, firmware, pixel-to-ground conversion and target
policy belong to other team members.
