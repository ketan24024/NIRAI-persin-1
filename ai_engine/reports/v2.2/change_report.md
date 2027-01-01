# Dataset v2.2 change report (2026-12-27, six exclusions)

Version `d83440e5c5c9`, derived from v2 `2049e0a26661` (not from v2.1). Folder: `ai_engine/data/processed/v2.2`.
Approved by Ketan Guthala. No model was trained or exported.

## Exclusions (files are only left out; originals and v2 keep them)
| Split | File | Boxes removed | Recorded in |
|---|---|---|---|
| train | agri_0_3564.jpeg (10) | 1 weed | review_decisions.csv |
| train | agri_0_3669.jpeg (11) | 1 weed | review_decisions.csv |
| train | agri_0_1858.jpeg (4) | 1 crop | review_decisions.csv |
| train | agri_0_4002.jpeg (12) | 9 crop | review_decisions.csv |
| val | agri_0_6339.jpeg (32) | 1 weed | review_decisions.csv |
| train | agri_0_462.jpeg | 1 weed | data/versions/v2.2_additional_exclusions.csv |

Reason for agri_0_462 (as approved): "It is a mirrored near-duplicate of excluded image agri_0_1858.jpeg, with a
conflicting class label. Keeping it could introduce contradictory training examples."

## Counts
| Split | Images v2 -> v2.2 | Crop boxes | Weed boxes | Both / crop only / weed only (v2.2) |
|---|---|---|---|---|
| train | 387 -> 382 | 563 -> 553 | 309 -> 306 | 80 / 208 / 94 |
| val | 82 -> 81 | 122 -> 122 | 66 -> 65 | 16 / 47 / 18 |
| test | 86 -> 86 | 96 -> 96 | 58 -> 58 | 19 / 45 / 22 |
| total | 555 -> 549 | 781 -> 771 | 433 -> 429 | |

## Checks
PASS: files equal v2 minus the six; none of their names, bytes or 31 manifest-listed publisher versions present;
images decode; labels valid and non-empty; no orphan labels; images and labels byte-identical to v2; test split
identical; no scene group in two splits; no byte-identical images; 1100 checksums match.

## Similarity recheck (`similarity_check.py`, `similarity_scores.json`)
- Six excluded photos against all 549 kept images: highest score 0.044. A low or zero score means no alignment
  was found, not proof that no copy exists.
- Looser feature-matching pass: no group spans two splits.
- Every pair of kept images sharing a scene (383 pairs): 15 score 0.80 or more, one above the 0.90 duplicate
  cut-off (agri_0_3720 / agri_0_5786, 0.969). Drawn in `similar_pairs.jpg`, listed in `similar_pairs.csv`.

## Known, not changed
Those 15 pairs are inherited from v2. Several look like flipped or rotated versions of one photo, or repeat shots.
Each pair is inside one split. By eye the main plants have the same class in both; some edge plants differ in
boxes or class. Three pairs are in the test split, which must stay unchanged.

## Previous build
The five-exclusion build (`049644738261`) is kept as `data/processed/v2.2_rc1`, with `data/versions/v2.2_rc1_*`
and `superseded_rc1/`. It is superseded: do not train on it. Its data.yaml still names `data/processed/v2.2`.

## Reproduce (from ai_engine/)
`python -m training.curate_reviewed` builds from both decision files and refuses to overwrite;
`--verify` re-checks without writing. Tests ran in the Linux VM on the laptop, not the Windows `.venv`.
Validation lost one image, so v2.2 validation scores are not directly comparable with v2 scores.
