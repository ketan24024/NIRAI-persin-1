# Dataset v2.3 change report (2026-12-28, one label class correction)

Version `9275c83ab5cc`, derived from v2.2 `d83440e5c5c9`. Folder: `ai_engine/data/processed/v2.3`.
Approved by Ketan Guthala. No model was trained or exported.

## Change
File `labels/train/figshare_sesame__IMG20230423070220_jpg.rf.7d7b2225e10034023fcad71f58769c99.txt`, line 2 (box b2):

    old: 0 0.81953125 0.0625 0.2890625 0.125
    new: 1 0.81953125 0.0625 0.2890625 0.125

One byte differs. Box a4 of the paired image (`...070101...23c111...`) was already weed and is unchanged.
Recorded in `data/versions/v2.3_label_corrections.csv`.

## Decision and its uncertainty
Reason as approved: "Both images show the same small plant. Its compound-looking leaflet arrangement visually
favours a weed classification over sesame. This is a provisional visual decision, not a confirmed botanical
identification."

Status: **provisional**. Not confirmed by a botanist or agronomist.
- Reviewer's note (Claude): in the crops of a4 and b2 the plant appears as a rosette of simple oval leaves; no
  compound leaflets are visible in it. The compound-looking plant in this pair is a different one, inside the large
  crop box (a1 / b1). The wording of the reason should be checked against the right plant.
- Publisher evidence is split by photograph: this plant is weed in all 7 publisher versions of capture 070101 and
  crop in all 6 versions of capture 070220. It does not settle the class.

## Identity check
Exact source image and label files match the v2.2 copies byte for byte. a4 projected into image B (536 feature
matches) overlaps b2 with IoU 0.58: same plant. b2 is wider than a4 and takes in some neighbouring foliage.
Coordinates were not changed.

## Class distribution (boxes)
| Split | Crop v2.2 -> v2.3 | Weed v2.2 -> v2.3 | Images both / crop only / weed only (v2.3) |
|---|---|---|---|
| train (382) | 553 -> 552 | 306 -> 307 | 81 / 207 / 94 |
| val (81) | 122 -> 122 | 65 -> 65 | 16 / 47 / 18 |
| test (86) | 96 -> 96 | 58 -> 58 | 19 / 45 / 22 |
| total (549) | 771 -> 770 | 429 -> 430 | |

## Checks
PASS: same images and splits as v2.2; images identical; only the listed label differs; test identical; images
decode; labels valid and non-empty; no orphan labels; manifest and checksums match.
Image set is unchanged from v2.2, so its exclusions and similarity findings still apply.
The other findings in `reports/v2.2/final_similarity_review.md` are not addressed here.

Note: the v2.2 version id was computed from image hashes only; v2.3's includes label hashes.

## Reproduce (from ai_engine/)
`python -m training.correct_labels` builds and refuses to overwrite; `--verify` re-checks without writing.
