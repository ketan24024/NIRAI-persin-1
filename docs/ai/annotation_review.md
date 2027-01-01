# Annotation review (dataset v2, version 2049e0a26661)

**No label was changed.** The findings below are visual judgements by Claude, not by an agronomist.
A person must confirm them before any correction.

## The 35 flagged images
All 35 are from the Kaggle set (24 train, 8 val, 3 test). Copies of one photo, produced by the publisher's
augmentation, do not carry the same classes. Numbers per image: `ai_engine/data/versions/v2_annotation_review_detail.csv`
(`number` follows the row order of `v2_annotation_review.csv`).

| Group | Count | Meaning |
|---|---|---|
| Same number of boxes, different class | 27 | A real contradiction: at least one copy is mislabelled |
| Different number of boxes | 8 | May be cropping by augmentation; needs a look |

## Fix first: the label we kept is contradicted by most copies
| # | Split | File | Kept label | Copies disagreeing | What it looks like |
|---|---|---|---|---|---|
| 1 | test | agri_0_1494 | weed | 2 of 3 | sesame |
| 3 | test | agri_0_7104 | crop | 5 of 6 | a castor-like plant, not sesame |
| 4 | train | agri_0_1858 | crop | 7 of 8 | a different, weedy plant |
| 10 | train | agri_0_3564 | weed | 5 of 6 | sesame |
| 11 | train | agri_0_3669 | weed | 2 of 3 | sesame |
| 12 | train | agri_0_4002 | crop (9 boxes) | 2 of 3 | tiny seedlings; cannot tell |
| 32 | val | agri_0_6339 | weed | 2 of 3 | sesame |

## Test image 11 (`IMG20230423064533`, Figshare)
- The central plant is labelled **weed**. It has white tubular flowers and narrow lance-shaped leaves, like the
  flowering sesame labelled **crop** in the photos taken a few minutes later (064919, 064928).
- All 11 augmented copies say weed, so the error (if it is one) was made in the original annotation.
- A box at the right edge of the same photo is labelled crop on a round-leaved plant. The two classes look swapped.
- The model predicts **crop (0.85)** for the central plant.
- Verdict: **very likely mislabelled.**

## Other observations
- Test image 46 is flagged item 1 above. The model predicts crop (0.83).
- Test image 10 (labelled crop): the model also says crop. Unresolved.
- Both "weed predicted as crop" errors in the test confusion matrix are images 11 and 46, the two suspect labels.
- Of the 6 "crop predicted as weed" boxes, at least 2 are on real sesame and at least 3 are on small grass-like
  or round-leaved plants labelled crop that do not look like sesame.

## Suggested next step
Have someone who knows sesame check the 7 images above and test image 11. Then make a new dataset version
(v2.1) with corrections listed in a file, leaving the originals and v2 untouched, and retrain.
Test-set numbers will then not be directly comparable with v2.

## Review procedure
1. Open `ai_engine/reports/v2/flag_review/index.html` in a browser. Entries marked CHECK FIRST come first.
2. Each entry shows the image kept in v2 and every publisher copy whose classes disagree. Green = crop, red = weed.
3. In `decisions.csv` beside it, fill `decision` with one of: `keep`, `change to crop`, `change to weed`,
   `exclude`, `unsure`. For images with several boxes, say which box in `notes`, with the reviewer's name.
4. Judge the plant, not the number of copies that agree. A second person should check every change.
5. If unsure, do not guess: write `unsure` or `exclude`.
6. Do not edit any label file. Accepted changes will be applied by script to a new dataset version (v2.1),
   keeping the originals and v2 as they are. Test items (number 1, 2, 3, T11) change the test set, so v2.1
   scores are then not directly comparable with v2.

Re-running `python -m training.flag_gallery` rebuilds the page and never overwrites `decisions.csv`.
No v2.1 has been made.

## 2026-12-27 outcome
Images 10, 11, 32, 4 and 12 were marked `exclude` (reviewer Ketan Guthala) and applied as dataset v2.2.
`agri_0_462.jpeg`, a mirrored copy of image 4 labelled weed, was also excluded from v2.2 with approval.
See `dataset_versions.md`. This replaces the earlier statement above that no curated version had been made.

## 2026-12-28 pair 8 class correction (provisional)
`IMG20230423070220...7d7b22...` box 2 changed from crop to weed in dataset v2.3 only (reviewer Ketan Guthala), to
match the same plant in `IMG20230423070101...23c111...`. Visual decision, not a botanical identification; see the
note on leaf description and publisher evidence in `ai_engine/reports/v2.3/change_report.md`.
