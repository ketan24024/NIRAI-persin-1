# Experiment comparison (validation split only)

Thresholds: weed = max F1, crop = max F2, both chosen on validation.

| model | size | weed AP50 | weed AP50-95 | crop AP50 | mAP50 | weed conf | weed P | weed R | weed F1 | crop P | crop R | crop-as-weed | weed R at 0.05 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| release_0.2.0 | 416 | 0.513 | 0.321 | 0.777 | 0.645 | 0.45 | 0.612 | 0.455 | 0.522 | 0.787 | 0.697 | 11 | 0.758 |
| e1_ft416_aug | 416 | 0.537 | 0.294 | 0.83 | 0.684 | 0.45 | 0.718 | 0.424 | 0.533 | 0.697 | 0.828 | 4 | 0.712 |
| e2_ft640_stopped9 | 640 | 0.477 | 0.227 | 0.774 | 0.625 | 0.35 | 0.5 | 0.53 | 0.515 | 0.681 | 0.754 | 12 | 0.788 |
| e4_ft416_v21 | 416 | 0.55 | 0.306 | 0.812 | 0.681 | 0.4 | 0.608 | 0.47 | 0.53 | 0.731 | 0.803 | 7 | 0.758 |
