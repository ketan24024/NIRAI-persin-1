# Training report: nirai_yolo11n_v2

## Configuration
| Item | Value |
|---|---|
| experiment | nirai_yolo11n_baseline |
| model | yolo11n.pt |
| data | configs/data.yaml |
| imgsz | 416 |
| epochs | 100 |
| batch | 8 |
| seed | 42 |
| device | cpu |
| workers | 0 |
| cache | False |
| patience | 25 |
| close_mosaic | 10 |
| dataset version | 2049e0a26661 |
| epochs completed | 90 |

## Environment
| Item | Value |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39 |
| torch | 2.16.0+cu132 |
| ultralytics | 8.4.253 |
| cuda_available | False |
| cuda_version | None |
| gpu | None |

## Model selection
YOLO11n is the smallest YOLO11 variant: small enough for on-phone inference, with a standard
box-and-score output that needs only confidence filtering and NMS on the phone. It starts from
COCO-pretrained weights because the dataset has few independent scenes.

## Best epoch (validation split, chosen by Ultralytics fitness)
epoch 65: precision 0.632, recall 0.645, mAP@0.5 0.645, mAP@0.5:0.95 0.435

These are validation numbers used for model selection. Held-out test results are in `model_evaluation.md`.

## Reproduce
`python -m training.train --epochs 100 --imgsz 416 --batch 8 --device cpu`
Exact bit-for-bit repetition is not guaranteed across different hardware or library versions.
