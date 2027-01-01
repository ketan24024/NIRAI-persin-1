# Integration recommendation: WeedCrop (2026-12-26)

## Decision: 3. Useful only for visual research
Do not add it to NIRAI training, validation or test data.

| Reason | Evidence |
|---|---|
| Wrong crop | crop classes are beet, carrot, zucchini, pumpkin, radish; no sesame |
| Missing weed labels | visible on the contact sheets; unlabelled weeds teach a detector that weeds are background |
| Very different object scale | median weed side 10 px at 416 input, against 136 px in NIRAI v2 |
| Heavy built-in augmentation | train is 823 photos tripled, often with filled borders |
| Internal leakage | 21 near-duplicate pairs across its splits |

## Why not weed-only auxiliary (option 2) as it stands
Dropping the crop boxes does not fix the missing weed boxes. It would become a candidate only after:
1. starting from the original Mendeley download, not this augmented export;
2. completing weed boxes on a selected set of field images;
3. tiling large images so weeds are not reduced to about 10 px;
4. splitting by scene, using it in train only, and leaving NIRAI val/test as they are;
5. a small trial judged on NIRAI validation with the same bar as the 2026-12-26 cycle.
That is labelling work plus a training cycle; it needs your approval and is not started.

## Allowed uses now
Looking at small weeds, lamp and soil variation and the down-facing viewpoint; planning NIRAI field photos.

## Better use of the same effort
Photograph sesame and weeds with the rover camera and label every visible weed.
