# Figshare Sesame Dataset audit (2026-12-22)

**Status: audited, NOT merged. Waiting for Person 1's approval.** Existing images, labels and splits unchanged.

## Source and integrity
| Field | Value |
|---|---|
| Page | https://figshare.com/articles/dataset/Sesame_Dataset/29965277/1 |
| File link | https://figshare.com/ndownloader/files/57354258 |
| Obtained | 2026-12-22, ZIP placed in the project folder by Person 1 (automated attempts failed) |
| File | `ai_engine/data/raw/figshare_sesame/owndataset1.zip` (unchanged) |
| Size | 222,298,571 bytes (page shows 212 MB) |
| SHA-256 | 99422d591265857e95354c8a5c5e8c34989e71de62952f010b49540f7cc5cec0 |
| Integrity | `unzip -t` passed; no links or unsafe paths. No publisher checksum was compared. |
| Working copy | `ai_engine/data/working/figshare_sesame/` (now ignored by Git) |

## Licence and provenance
- figshare record (author Sandip Sonawane): **CC BY 4.0**.
- `data.yaml` and the Roboflow page it names (user "freelance"): **Public Domain**.
  https://universe.roboflow.com/freelance-lh5yf/freelance-cdxrt/dataset/2
- The relationship between the two uploaders is unknown. Recommendation: credit Sonawane under CC BY 4.0.
- The bundled `*.cache` files were not opened.

## Contents
- 2148 JPEG images, all 640x640; 2148 YOLO box label files (5955 boxes, 5 fields per line).
- No unreadable images, missing or orphan labels, malformed lines or zero-size boxes.
- Classes are named only `0` and `1`. From 24 sample photos with boxes drawn: **0 = sesame, 1 = weed**.

| Split (as published) | Images | Sesame boxes | Weed boxes | Both | Sesame only | Weed only |
|---|---|---|---|---|---|---|
| train | 1990 | 2738 | 2779 | 884 | 705 | 401 |
| valid | 77 | 112 | 100 | 34 | 24 | 19 |
| test | 81 | 124 | 102 | 32 | 30 | 19 |

## Duplicates
- 321 redundant files (260 sets of byte-identical images); **1827 unique images**. Identical copies have identical labels.
- Unique images: 805 with both classes, 657 sesame only, 365 weed only; 2520 sesame and 2504 weed boxes.
- File names show **270 source photos** (118 with both classes), dated 2023-04-12 (144) and 2023-04-23 (126).
  Roboflow reports 837 source images, so some photos appear to have been uploaded more than once.
- Feature matching merges the 270 into **252 scenes** (`scripts/audit_scenes.py`).
- **The published split leaks: 100 source photos appear in more than one split** (6 identical-image sets cross splits).
  Scores measured on it would be inflated. Do not use it.

## Against the existing Kaggle set
- No identical files or identical pixels.
- No shared scenes between one image per figshare source photo (270) and one per existing group (275).
  This is a representative check, not every pair.

## Label quality (visual reading of 24 samples, not an expert review)
- Some visible plants have no box, especially small ones and background grass.
- A few class labels look doubtful. See `ai_engine/reports/figshare_samples/sheet1.jpg`, `sheet2.jpg`.
- Machine-readable counts: `ai_engine/reports/figshare_audit.json`.

## Recommendation
Use it. Before merging: keep the 1827 unique images, discard the published split, group by source photo and
scene so a group stays in one split, and review a larger label sample (all images in any test set).
It does not replace photos from the robot's own camera.
