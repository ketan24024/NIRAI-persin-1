# Dataset

Current: **v2.4** (`data/processed/v2.4`, id `f1cdaec2f1c8`). Full history: ../dataset_versions.md.

| Split | Images | Crop boxes | Weed boxes |
|---|---|---|---|
| train | 380 | 532 | 307 |
| val | 80 | 120 | 65 |
| test | 86 | 96 | 58 |
| all | 546 | 748 | 430 |

v2.4 is v2.3 without three flipped copies of photos that stay in the set (`data/versions/v2.4_exclusions.csv`).
The selection was made by Claude from an alignment measurement, on Ketan Guthala's instruction; it was not a
human image review. Across 383 same-scene pairs, these three aligned to 0.77, 0.94 and 1.0 px (90th percentile);
the next closest pair was 2.65 px and was kept. The test split is byte-identical to v2.

Checks at build: images decode, labels valid and non-empty, no orphan labels, no identical images, no scene in
two splits, test unchanged, checksums match (`data/versions/v2.4_checksums.sha256`). Class ids: 0 crop, 1 weed.

Still open (no label was changed for these): similar pairs 5, 11 and 15 (box convention or missed plants),
missing boxes in test pairs 4 and 14 (test stays frozen), and the v2.3 class correction, which is provisional.

Sources: R. Dabhi, Kaggle, CC0 1.0; Sandip Sonawane, figshare doi 10.6084/m9.figshare.29965277.v1 (listed
CC BY 4.0, bundled file says Public Domain). See ../attribution.md.
