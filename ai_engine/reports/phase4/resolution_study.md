# Resolution study (simulation)

Model and thresholds: release 0.2.0.
Matching IoU 0.5. Thresholds are unchanged in every row.

## val (82 images)

| Input | crop P | crop R | weed P | weed R | crop-as-weed | boxes |
|---|---|---|---|---|---|---|
| as stored (512/640), release preprocessing | 0.787 | 0.697 | 0.694 | 0.379 | 7 | 144 |
| 320 square | 0.833 | 0.574 | 0.7 | 0.318 | 7 | 114 |
| 416 square | 0.8 | 0.689 | 0.676 | 0.379 | 7 | 142 |
| 480 square | 0.798 | 0.648 | 0.697 | 0.348 | 7 | 132 |
| 640 square | 0.792 | 0.689 | 0.714 | 0.379 | 7 | 141 |
| 1280 square, bilinear to 416 | 0.79 | 0.68 | 0.694 | 0.379 | 7 | 141 |
| 1280 square, area to 416 | 0.796 | 0.672 | 0.676 | 0.348 | 7 | 137 |
| 4:3 frame, not cropped | 0.862 | 0.664 | 0.684 | 0.394 | 9 | 132 |

## test (86 images)

| Input | crop P | crop R | weed P | weed R | crop-as-weed | boxes |
|---|---|---|---|---|---|---|
| as stored (512/640), release preprocessing | 0.787 | 0.771 | 0.718 | 0.483 | 6 | 133 |
| 320 square | 0.875 | 0.656 | 0.711 | 0.466 | 7 | 110 |
| 416 square | 0.811 | 0.76 | 0.725 | 0.5 | 6 | 130 |
| 480 square | 0.854 | 0.729 | 0.684 | 0.448 | 6 | 120 |
| 640 square | 0.82 | 0.76 | 0.718 | 0.483 | 6 | 128 |
| 1280 square, bilinear to 416 | 0.791 | 0.75 | 0.725 | 0.5 | 6 | 131 |
| 1280 square, area to 416 | 0.821 | 0.719 | 0.675 | 0.466 | 8 | 124 |
| 4:3 frame, not cropped | 0.809 | 0.75 | 0.717 | 0.569 | 4 | 135 |
