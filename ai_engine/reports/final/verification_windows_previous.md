# Release verification

Release `releases/0.2.0`.

## Environment

- when: 2026-12-26T10:46:09
- system: Windows-11-10.0.26300-SP0
- processor: Intel64 Family 6 Model 154 Stepping 3, GenuineIntel
- python: 3.13.15
- torch: 2.16.0
- ultralytics: 8.4.253
- onnxruntime: 1.32.0
- ai-edge-litert: 2.5.0
- numpy: 2.5.5
- opencv-python: 5.1.0.95

## Checks

| Check | Result |
|---|---|
| release files match manifest.json | PASS |
| pytorch: inference, boxes, classes, confidence (97 images) | PASS |
| pytorch: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| onnx: inference, boxes, classes, confidence (97 images) | PASS |
| onnx: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| tflite: inference, boxes, classes, confidence (97 images) | PASS |
| tflite: boxes map back to frame pixels (scale and offset, worst IoU 0.995) | PASS |
| onnx vs pytorch | PASS 97/97 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| tflite vs pytorch | PASS 97/97 images; worst IoU 1.000, worst confidence difference 0.0001 (over matching images) |
| pytorch vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| onnx vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |
| tflite vs expected output shipped in the release | PASS 11/11 images; worst IoU 1.000, worst confidence difference 0.0000 (over matching images) |

## Speed and size

CPU, one frame at a time, 50 frames after warm-up, includes preprocessing and NMS.

| Format | Size MB | Load s | Median ms | 95th percentile ms |
|---|---|---|---|---|
| pytorch | 5.48 | 1.99 | 40.8 | 46.8 |
| onnx | 10.57 | 0.23 | 17.9 | 20.1 |
| tflite | 10.62 | 1.45 | 76.7 | 86.4 |

## Resolution sensitivity (information, not pass/fail)

Fixed images whose number of detections changes when the same photo is enlarged 2x (bilinear):

- pytorch: 2/11
- onnx: 2/11
- tflite: 2/11
