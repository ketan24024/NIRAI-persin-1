# Weed improvement cycle, 2026-12-26: Release 0.3.0 not created

Release 0.2.0 stays the current release. No candidate passed the bar set before the final run:
on validation, weed F1 at least +0.05 and weed AP50 at least +0.03 over 0.2.0, with no more crop-as-weed.

| candidate | change | weed F1 vs 0.2.0 | weed AP50 vs 0.2.0 | crop-as-weed (0.2.0: 11) |
|---|---|---|---|---|
| e1_ft416_aug | fine-tune, stronger augmentation | +0.011 | +0.024 | 4 |
| e2_ft640_stopped9 | 640 px, stopped at 9 of 25 epochs (inconclusive) | -0.007 | -0.036 | 12 |
| e4_ft416_v21 | e1 settings, 24 conflicting train images left out | +0.008 | +0.037 | 7 |

Full numbers: experiments.md. Validation has 66 weed boxes, so differences this small may be noise.
The test split was not evaluated in this cycle, so there are no new test results.
Validation thresholds differ from 0.2.0's shipped ones (weed 0.55, max F0.5): here weed = max F1 for every model.
Re-tuning alone moves 0.2.0 on validation from precision 0.694 / recall 0.379 (at 0.55) to 0.612 / 0.455 (at 0.45).

## Error audit (validation, 0.2.0 at its shipped thresholds): 25 of 66 weeds found
26 below threshold, 8 badly placed box, 5 called crop, 2 no detection. Dark weeds 0 of 11, weeds under 5% of the
image 4 of 25, images with 4+ weeds 4 of 28. Weed recall at confidence 0.05 is only 0.77, so the 80% target is
out of reach by thresholds. Grass weeds appear to be boxed inconsistently (visual observation).

## Labels
No label was changed. Visual check of the 35 flagged images (not a botanist): 28 look right; 1, 10, 11, 32
(labelled weed, look like sesame) and 3 (labelled crop, looks like castor) look wrong; 4 and 12 unsure.
They wait for human confirmation in reports/v2/flag_review/decisions.csv.

## Next data work (not started)
Photos from the rover camera, including dim light and small weeds; consistent one-plant-per-box weed labels;
optionally WeedVision-14 (CC BY 4.0, not downloaded or inspected).
