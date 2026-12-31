# Dataset versions

| Version | Folder | Id | Images (train/val/test) | Notes |
|---|---|---|---|---|
| v1 | data/processed/v1 | - | - | first Kaggle-only build |
| v2 | data/processed/v2 | 2049e0a26661 | 387/82/86 | combined, deduplicated; used by Release 0.2.0 |
| v2.1 | not present on the laptop | see reports/v3 | train reduced, val/test as v2 | experiment copy without all flagged train images |
| v2.2 | data/processed/v2.2 | d83440e5c5c9 | 382/81/86 | v2 minus six approved exclusions |
| v2.3 | data/processed/v2.3 | 9275c83ab5cc | 382/81/86 | v2.2 with one provisional class correction (crop to weed) |
| v2.2_rc1 | data/processed/v2.2_rc1 | 049644738261 | 383/81/86 | superseded five-exclusion build; do not use |

v2.2 keeps 15 similar same-split pairs inherited from v2: see `ai_engine/reports/v2.2/change_report.md`.
v2.2 is not used by any model or release.

**v2.4** (2026-12-28, id f1cdaec2f1c8, current): v2.3 without three flipped copies (agri_0_3720, agri_0_2533 in train; IMG_20230412_183222 in val). 546 images, 380/80/86; boxes crop 748, weed 430. Test unchanged. Chosen by Claude from alignment measurements on Ketan Guthala's instruction, not a human image review.
