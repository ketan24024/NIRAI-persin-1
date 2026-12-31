# Export parity report

Reference: `models/nirai_yolo11n_v2/best.pt`. 11 fixed images, 41 reference detections.
Pass rule: same count and classes, box IoU >= 0.95, confidence difference <= 0.02.

| Exported model | Images matching | Worst IoU | Worst confidence diff | Result |
|---|---|---|---|---|
| `nirai.onnx` (10.6 MB) | 11/11 | 1.000 | 0.0000 | PASS |
| `nirai.tflite` (10.6 MB) | 11/11 | 1.000 | 0.0000 | PASS |

Parity was checked on a PC with the same Python preprocessing and NMS. It verifies the exported
network and decoding, **not** the Android code, which must be checked against
`export/parity_expected.json` on the phone.
