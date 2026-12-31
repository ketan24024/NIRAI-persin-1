# Model evaluation

- Model: `models/nirai_yolo11n_v2/best.pt` (5.48 MB PyTorch checkpoint)
- Split: **test**, 86 images (no scene shared with other splits), 154 labelled boxes, dataset `2049e0a26661`
- Thresholds: {'crop': 0.4, 'weed': 0.55}, NMS IoU 0.45

## Threshold-free metrics (Ultralytics val)
| Class | Precision | Recall | F1 | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|---|
| crop | 0.856 | 0.76 | 0.805 | 0.851 | 0.662 |
| weed | 0.614 | 0.577 | 0.595 | 0.618 | 0.378 |
| all | | | | 0.734 | 0.52 |

(P/R in this table are at Ultralytics' own best-F1 threshold.)

## At the configured thresholds (what the phone would do)
| Class | Boxes | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| crop | 96 | 74 | 20 | 22 | 0.787 | 0.771 | 0.779 |
| weed | 58 | 28 | 11 | 30 | 0.718 | 0.483 | 0.577 |

## Confusion matrix (rows = truth, columns = prediction)
| | crop | weed | background/none |
|---|---|---|---|
| crop | 74 | 5 | 17 |
| weed | 2 | 28 | 28 |
| background/none | 18 | 6 | 0 |

## Safety-critical: crop predicted as weed
**6 of 96 crop boxes** had a weed box on them.
This counts weed boxes overlapping a crop (IoU >= 0.5 or centred inside it) that no real weed explains.

## By source dataset
| Source | Images | crop P | crop R | weed P | weed R | crop-as-weed |
|---|---|---|---|---|---|---|
| figshare_sesame | 43 | 0.86 | 0.685 | 0.696 | 0.39 | 6 |
| sesame_cc0 | 43 | 0.725 | 0.881 | 0.75 | 0.706 | 0 |

## Recall by box size
| Size | Found / total |
|---|---|
| small (<1% of image) | 4 / 11 |
| medium (1-10%) | 18 / 43 |
| large (>10%) | 80 / 100 |

## Recall by image brightness
| Group | Images | crop | weed |
|---|---|---|---|
| darkest third | 29 | 0.657 | 0.438 |
| middle third | 28 | 0.852 | 0.533 |
| brightest third | 29 | 0.824 | 0.545 |

## Synthetic perturbations of the same images (not field evidence)
| Change | crop recall | weed recall | weed precision | crop-as-weed |
|---|---|---|---|---|
| dark x0.4 | 0.802 | 0.431 | 0.641 | 5 |
| over-exposed | 0.479 | 0.397 | 0.59 | 12 |
| blur sigma 2.5 | 0.344 | 0.241 | 0.483 | 14 |
| rotated 90 | 0.76 | 0.397 | 0.5 | 7 |

## Latency and size
Median 31.4 ms, p95 32.2 ms per frame (preprocess + model + NMS, x86_64 CPU, 2 cores). **This is not phone performance.**

## Error gallery
`reports/error_gallery/` (white = ground truth): {'missed_weed': 8, 'missed_crop': 8, 'false_box': 8, 'wrong_class': 7, 'crop_as_weed': 5}
