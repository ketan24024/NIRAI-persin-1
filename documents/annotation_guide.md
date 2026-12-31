# Annotation guide (P1-03)

Tool: CVAT or Roboflow. Export **YOLO detection** format: one `.txt` per image, lines of
`class cx cy width height`, all 0..1. Class order is fixed: `0 crop`, `1 weed`.

## Box rules
1. Box all visible tissue of one plant, tightly. Do not include its shadow.
2. Label **every** plant in the image, including small seedlings. Unlabelled plants teach the model they are soil.
3. Occluded plant: box the visible part only.
4. Overlap: separate boxes, overlap is allowed. Never merge crop and weed into one box.
5. Not sure of the class: move the image to an `uncertain/` folder. Do not guess.
6. Plant-free image: keep it with an **empty** `.txt`.

Class definitions and special cases: `detection_requirements.md`.

## Adding your own photos
1. Put images and labels in `ai_engine/data/raw/team_photos/`.
2. Add `groups.csv` with columns `file,session` (one session per field visit or video). A session never crosses splits.
3. Never label video frames as independent data: give the whole video one session.

## Review
A second member checks at least 10% of images (all crop-near-weed images). Record disagreements and
resolutions below.

| Date | Reviewer | Images checked | Disagreements | Resolution |
|---|---|---|---|---|
| — | **not yet done** | 0 | — | — |

The downloaded dataset's labels have **not** been peer reviewed. A visual spot check of samples found
unlabelled seedlings and at least one doubtful class label.
