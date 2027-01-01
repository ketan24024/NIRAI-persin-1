# Model evaluation summary: nirai_yolo11n_v2

Generated detail: `ai_engine/reports/model_evaluation.md`, `training_report.md`, `threshold_sweep.md`,
`metrics_test.json`, plots in `ai_engine/runs/nirai_yolo11n_v2/` and `runs/eval_test/`, errors in
`reports/error_gallery/`. The interim v1 results are kept in `reports/v1_interim/`.

## Training (actual)
| Item | Value |
|---|---|
| Where | Claude cloud workspace, Linux, 2 CPU cores, no GPU (**not** the Windows laptop) |
| Model | YOLO11n, COCO-pretrained, 416 px, batch 8, seed 42 |
| Data | v2 (2049e0a26661): train 387, val 82, test 86 |
| Epochs | 90 of 100 (early stop, patience 25); best at epoch 65 |
| Duration | 5768 s (1.60 h), about 64 s per epoch |
| Checkpoint | `models/nirai_yolo11n_v2/best.pt`, 5.48 MB |

| Epoch | train box | train cls | val box | val cls | val mAP50 | val mAP50-95 |
|---|---|---|---|---|---|---|
| 1 | 1.52 | 2.40 | 1.24 | 2.81 | 0.375 | 0.227 |
| 10 | 1.37 | 1.54 | 1.40 | 1.59 | 0.541 | 0.307 |
| 20 | 1.27 | 1.31 | 1.26 | 1.19 | 0.594 | 0.369 |
| 40 | 1.09 | 1.09 | 1.13 | 1.05 | 0.636 | 0.402 |
| 65 | 1.02 | 0.90 | 1.05 | 0.91 | 0.645 | 0.435 |
| 90 | 0.90 | 0.74 | 1.04 | 0.95 | 0.612 | 0.409 |

Training loss kept falling after epoch 65 while validation stopped improving: more epochs will not help.

## Test set (86 images, 154 boxes)
| Class | Precision | Recall | F1 | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| crop | 0.856 | 0.760 | 0.805 | 0.851 | 0.662 |
| weed | 0.614 | 0.577 | 0.595 | 0.618 | 0.378 |
| all | | | | 0.734 | 0.520 |

At the thresholds chosen on validation (crop 0.40, weed 0.55):
crop P 0.787 / R 0.771, weed P 0.718 / R 0.483.

| truth \ predicted | crop | weed | missed |
|---|---|---|---|
| crop | 74 | 5 | 17 |
| weed | 2 | 28 | 28 |
| background | 18 | 6 | |

6 of 96 crop boxes had a weed box on them.

Validation (mAP50 0.645) is well below test (0.734). With about 60 scenes in each split, expect swings of this size.
Some test labels are doubtful (`annotation_review.md`), so these numbers carry that error too.

## Is it good enough?
**No, not for automatic extraction.** It misses about half the weeds at the operating threshold, and it
sometimes marks a crop as weed. It is usable for integration work and a supervised demo where a person
confirms each target.

Weakest points: weeds on Figshare-style images (recall 0.39), small plants (4 of 11 found), dark images,
and blur or over-exposure (synthetic test: crop-as-weed rises from 6 to 12-14).

## More data is needed. In order of value
1. **Your own photos from the rover camera**, at its height and angle, in your lighting. A starting target
   (an estimate, not a proven threshold) is 200-300 different scenes with many weeds and small plants.
   Label with `annotation_guide.md`; keep whole scenes in one split; keep some as a field-only test set.
2. **Correct the doubtful labels** already found.
3. Optional public additions, each needing licence and label checks before use:

| Source | Licence | Note |
|---|---|---|
| [Sesame Plant Segmentation (Tijjani)](https://www.kaggle.com/datasets/ismailismailtijjani/sesame-plant-detection-dataset) | MIT | 293 images, sesame only; weeds must be labelled first |
| [sesame weed detection (Roboflow)](https://universe.roboflow.com/potatao-weeds/sesame-weed-detection) | not checked | contents and size not checked |
| [Sesame Detection (Roboflow, CropWeedData)](https://universe.roboflow.com/cropweeddata-ulhbd/sesame-detection) | not checked | contents and size not checked |

The Roboflow "sandip/sesame-weed" set appears to be the Figshare data already used, by the same author.
Nothing was downloaded or added.
