# Training and evaluation

Official model: Release 0.2.0 (YOLO11n, 416 px, trained on v2, 90 epochs, cloud CPU). History: ../model_evaluation.md.

## Test set (86 images, 154 boxes, unchanged since v2), re-measured 2026-12-28 in the cloud
| Class | Precision | Recall | AP50 | AP50-95 |
|---|---|---|---|---|
| crop | 0.856 | 0.760 | 0.851 | 0.662 |
| weed | 0.614 | 0.577 | 0.618 | 0.378 |

At the shipped thresholds: crop P 0.787 / R 0.771 / F1 0.779; **weed P 0.718 / R 0.483 / F1 0.577**.

| truth \ predicted | crop | weed | missed |
|---|---|---|---|
| crop | 74 | 5 | 17 |
| weed | 2 | 28 | 28 |
| background | 18 | 6 | |

- Crop boxes with a false weed box on them: 6 of 96.
- Small weeds (under 1% of the image): 0 of 3 found on test, 0 of 2 on validation. Too few to measure well.
- Weed recall by source: figshare 0.39, Kaggle 0.71.

## Validation on v2.4 (80 images)
AP50 crop 0.781, weed 0.525. At shipped thresholds: crop P 0.790 / R 0.692; weed P 0.694 / R 0.385; crop-as-weed 7.

## No new candidate was trained (2026-12-28)
- v2.4 differs from the training data only by a few removed images (train 387 to 380) and one provisional class flip.
- A larger change tried earlier (E4, 24 conflicting images left out) gained 0.008 weed F1 on validation, against
  a required 0.05. E1 (augmentation) gained 0.011. E2 (640 px) was stopped early and was inconclusive.
- The main limits are too few weed examples and inconsistent weed boxing, which cleanup of this size does not fix.
This is a judgement from those results, not a measurement of a v2.4-trained model. Release 0.2.0 is retained.

Next useful step: photos from the rover camera with small weeds and dim light, labelled one plant per box.
