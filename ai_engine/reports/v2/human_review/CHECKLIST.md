# Human label review checklist

No label has been changed. Do this in order.

1. Open `index.html` in this folder in a web browser. `images/` holds the same pictures as separate files.
2. Ask someone who knows sesame to review if you are not sure yourself.
3. For 10, 11, 32, 4 and 12: compare the original with the labelled picture and judge the plant itself.
   Do not decide by how many copies agree.
4. In `review_decisions.csv` fill one row each:
   - `decision`: `keep`, `relabel` or `exclude`
   - `new_label`: `crop` or `weed` (only for relabel)
   - `box_numbers`: which boxes (the numbers in the picture), e.g. `2;5`, or `all`
   - `reason`, `reviewer`, `review_date`
5. If you cannot tell what a plant is, choose `exclude` and say so in `reason`.
6. Do not edit any label file. Save the CSV as CSV (not .xlsx).
7. Images 1, 3 and T11 are test images. Leave their labels as they are; they are shown for information.

This CSV is the one to fill. The older `../flag_review/decisions.csv` is left untouched.
Accepted changes would be applied later, by script, to a new dataset version; that needs your go-ahead.
