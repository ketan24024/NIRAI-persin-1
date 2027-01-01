# Dataset v2.5 (2027-01-01): label decisions by Ketan Guthala

Version `9573007f63c5`, derived from v2.4 `f1cdaec2f1c8`. Folder `ai_engine/data/processed/v2.5`.
543 images (377/80/86). v2.4 unchanged. Test split byte-identical. No model trained on it; Release 0.2.0 unchanged.

- Pair 5: added one crop box to `agri_0_1771` (projected from `agri_0_4276`, checked by eye).
- Pair 8: left out `IMG20230423070220` (class uncertain). This removes the provisional v2.3 crop-to-weed change.
- Pair 11: left out `IMG20230423070522` and `IMG_20230412_180644` (inconsistent row boxing).
- Pair 15: added one weed box to `IMG20230423064936`. The automatic projection missed the seedling, so the box
  was placed by eye.

Boxes: train 526 crop / 307 weed. Records: `data/versions/v2.5_label_decisions.csv`, `v2.5_manifest.csv`.
Checks: every image has a label file, coordinates in range, test split identical.
The version id covers image and label hashes (earlier `curate_reviewed.py` ids covered images only).
Still open: missing boxes in test pairs 4 and 14 (test split stays frozen).
Decisions are the reviewer's visual judgement, not a botanist's.
