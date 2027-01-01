# Dataset selection (P1-02)

Full register: `ai_engine/data/dataset_sources.csv`. Access date 2026-12-22.

## Chosen: sesame crop and weed (CC0)
- Real field photos, ready-made YOLO boxes, licence allows use and redistribution.
- Downloaded from a GitHub mirror because Kaggle was not reachable. Compare with the Kaggle original when you can.

## Problems found on inspection (they limit what the model can claim)
1. **Augmented copies.** The author states 546 originals became 1300 images. Our grouping finds
   **275 independent scenes**. Copies are kept inside one split.
2. **Only 2 images contain both crop and weed.** Separating a crop from an adjacent weed is essentially untested.
3. **Each class tends to fill the frame**, so the model may use background or framing as a cue.
4. **Small seedlings are partly unlabelled**, which distorts training and precision.
5. Augmentation smear and mirrored borders are visible in some images.
6. No field/session metadata, so the same field is probably in train and test: results are optimistic for a new field.

## Not used
CWFID, CottonWeedDet12 and CropAndWeed carry non-commercial terms. The Food-crops set (CC BY 4.0 per a
secondary listing) is a candidate to add after its licence is confirmed on Mendeley.

## Label mapping
Sesame source: 0 -> crop, 1 -> weed. Declared in `configs/class_mapping.yaml`; any new dataset needs its own
entry, and unlisted class ids are rejected.

## What is still needed (most valuable first)
1. 300+ photos from the mounted rover camera, **with crop and weed close together**, over several sessions.
2. Plant-free soil, shadow and debris frames (empty label files).
3. A second reviewer for a label sample.
