# External dataset audit: WeedCrop.v1i.yolov5pytorch (2026-12-26)

Read-only audit. No dataset, split, model or release was changed; nothing was merged or trained.
**Decision: 3, useful only for visual research.** Reasons in `integration_recommendation.md`.

## A. Structure
| Split | Images | Labels | Original photos | Crop boxes | Weed boxes | Weed share |
|---|---|---|---|---|---|---|
| train | 2,469 | 2,469 | 823 (3 augmented copies each) | 762 | 11,771 | 93.9% |
| valid | 235 | 235 | 235 | 47 | 1,558 | 97.1% |
| test | 118 | 118 | 118 | 85 | 696 | 89.1% |
| total | 2,822 | 2,822 | 1,176 | 894 | 14,025 | 94.0% |

- All images decode. All are JPEG RGB without EXIF orientation. No missing or orphan label files.
- 101 label files are empty, all in train. Many of those images still show plants.
- Sizes: mostly 1280x720; also 1000x750, 640x360, 640x480, 480x384 and their portrait forms (`dataset_statistics.json`).

## B. Annotations
- Syntax clean: every line has 5 fields, class 0 or 1, coordinates in range, positive size.
- Tiny objects: 6,442 boxes cover under 0.1% of their image. At NIRAI's 416 px input the median weed box side is
  **10 px** (valid+test); 88% are under 16 px. NIRAI v2 train weeds have a median side of **136 px**.
- **Incomplete (visual observation on samples, not counted):** many clearly visible weeds have no box, and most
  large crop plants in the field images have no box. Frames 32671/32673 show the same ground with 6 and 1 boxes.

## C. Duplicates and leakage
- Exact duplicates (SHA-256): none. No original filename appears in two splits.
- Near duplicates under different filenames (64-bit DCT hash, rotations/flips considered): 1,870 pairs at
  distance <= 6, of which **21 cross a split** (11 at distance <= 2). Those inspected are consecutive frames of one
  spot, so the published valid/test scores would be optimistic.
- Against NIRAI v2 (555 images): no exact or near match.

## D. Visual quality (`sample_contact_sheets/`, random seed 42)
- Two scene types: outdoor vegetable rows seen straight down (bare cracked soil, tyre tracks, row crop), and
  greenhouse trays, some under pink or yellow lamps. A few images show black sheeting over granular substrate.
- Train augmentation (90 degree turns, shear, brightness) leaves black or grey wedges; 1,203 train images are
  more than 5% near-black.
- Down-facing view is plausibly similar to a rover camera; NIRAI's camera height is not confirmed. No sesame seen.

## E. Compatibility
- `crop` here means beetroot, carrot, zucchini, pumpkin, radish or black radish (source paper). It is **not sesame**.
- Mapping it to NIRAI `crop` would teach that these plants are the plant to keep, and would add Latvian
  vegetables to a class the rover relies on to avoid damaging sesame.
- Weed species are Latvian (goosefoot, catchweed, pennycress, shepherd's purse, chamomile, wild buckwheat,
  field pansy, quickweed).

## F. Licence and provenance
- Bundle: only `data.yaml` (classes); no README or licence file.
- Original: K. Sudars, "Data for: Dataset of annotated food crops and weed images for robotic computer vision
  control", https://data.mendeley.com/datasets/nj4vtk4tt6/1, **CC BY 4.0**, 1,176 images, 7,853 annotations.
  Paper: https://doi.org/10.1016/j.dib.2020.105833 (describes 1,118 images).
- Re-export: the split sizes and augmentations match
  https://universe.roboflow.com/new-workspace-csmgu/weedcrop-waifl/dataset/1 (declares CC BY 4.0). This link is
  inferred; the download carries no metadata that proves it. A Kaggle copy showed no licence.
- Status: original licence **verified**; exact download route **unverified**. Any use must credit Sudars et al.
  and state the changes made.

## Method and limits
`audit_scan.py`, `audit_analyse.py`, `audit_extra.py`, `audit_sheets.py` (run with `python -I -B`).
`scan_cache.jsonl` and `nirai_v2_hashes.json` are their working caches. Annotation completeness and species
were judged by eye from samples; no botanist reviewed them.
