# Model evaluation

- Model: `models/_trial/best.pt` (26.54 MB PyTorch checkpoint)
- Split: **val**, 41 images (one per near-duplicate group), 68 labelled boxes, dataset `96e681e7c732`
- Thresholds: {'crop': 0.25, 'weed': 0.25}, NMS IoU 0.45

## Threshold-free metrics (Ultralytics val)
| Class | Precision | Recall | F1 | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|---|
| crop | 0.679 | 0.815 | 0.741 | 0.79 | 0.543 |
| weed | 0.793 | 0.549 | 0.649 | 0.628 | 0.346 |
| all | | | | 0.709 | 0.445 |

(P/R in this table are at Ultralytics' own best-F1 threshold.)

## At the configured thresholds (what the phone would do)
| Class | Boxes | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| crop | 54 | 47 | 27 | 7 | 0.635 | 0.87 | 0.734 |
| weed | 14 | 8 | 5 | 6 | 0.615 | 0.571 | 0.593 |

## Confusion matrix (rows = truth, columns = prediction)
| | crop | weed | background/none |
|---|---|---|---|
| crop | 47 | 0 | 7 |
| weed | 4 | 8 | 2 |
| background/none | 23 | 5 | 0 |

## Safety-critical: crop predicted as weed
**1 of 54 crop boxes** had a weed box on them.
This counts weed boxes overlapping a crop (IoU >= 0.5 or centred inside it) that no real weed explains.

## Recall by box size
| Size | Found / total |
|---|---|
| small (<1% of image) | 6 / 6 |
| medium (1-10%) | 11 / 18 |
| large (>10%) | 38 / 44 |

## Recall by image brightness
| Group | Images | crop | weed |
|---|---|---|---|
| darkest third | 14 | 0.889 | 0.5 |
| middle third | 13 | 1.0 | 0.5 |
| brightest third | 14 | 0.808 | 1.0 |

## Synthetic perturbations of the same images (not field evidence)
| Change | crop recall | weed recall | weed precision | crop-as-weed |
|---|---|---|---|---|
| dark x0.4 | 0.722 | 0.571 | 0.471 | 2 |
| over-exposed | 0.778 | 0.643 | 0.529 | 1 |
| blur sigma 2.5 | 0.481 | 0.5 | 0.318 | 8 |
| rotated 90 | 0.778 | 0.5 | 0.636 | 1 |

## Latency and size
Median 2665.8 ms, p95 3357.6 ms per frame (preprocess + model + NMS, x86_64 CPU, 2 cores). **This is not phone performance.**

## Error gallery
`reports/error_gallery/` (white = ground truth): {'missed_crop': 4, 'crop_as_weed': 1, 'false_box': 8, 'missed_weed': 2, 'wrong_class': 4}
