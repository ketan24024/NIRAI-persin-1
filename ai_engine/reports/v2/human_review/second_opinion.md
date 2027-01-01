# Second-opinion review of flagged images 10, 11, 32, 4 and 12 (2026-12-27)

Reviewer: Claude (AI). Not a botanist. These are visual judgements to help a person decide, not decisions.
No label, image, split, dataset version or model file was changed. `review_decisions.csv` was not filled in.

## What was examined
- The original files in `data/raw/sesame_cc0/` (512x512 is their stored size), enlarged for viewing.
- Publisher copies: 10 (5 copies), 11 (2), 32 (2), 4 (4 of 7 viewed), 12 (2).
- The copies are flips, rotations, padding and brightness changes of the same photo. They show no new view of
  a plant; they only show how the publisher labelled it. Agreement between copies is not evidence of truth.

## Images 10, 11, 32 and 4

### 10, `agri_0_3564.jpeg` (kept: 1 weed; the 5 viewed copies: crop)
- Seen: deeply divided, toothed leaves with clear veins, in opposing groups around one stem.
- Judgement: **likely sesame**, confidence moderate. The lower leaves of sesame can be lobed; from a top view
  other plants with divided leaves cannot be fully ruled out.
- Box: fits the main plant. A partial leaf of another plant at the top edge has no box.

### 11, `agri_0_3669.jpeg` (kept: 1 weed; copies: crop)
- Seen: toothed leaves with strongly impressed veins, in opposite pairs; a smaller rounded-leaf shoot upper left.
- Judgement: **likely sesame**, confidence moderate. Whether the upper-left shoot belongs to the same plant
  cannot be seen.
- Box: covers the main plant and that shoot. Similar plants at the left and bottom edges have no box.

### 32, `agri_0_6339.jpeg` (kept: 1 weed; copies: crop)
- Seen: long-stalked, lance-shaped to oval leaves, mostly smooth edges with a few teeth; large leaves appear in
  crosswise pairs with small paired leaves at the tip.
- For sesame: paired arrangement. Against: leaf colour, long stalks and mostly smooth edges differ from 10 and 11;
  the plant also resembles some broadleaf weeds (amaranth-like). Stem attachment cannot be checked from above.
- Judgement: **uncertain**, confidence low. My two earlier views of this image differed for this reason.
- Box: covers almost the whole frame and includes parts of neighbouring leaves. Not a clear box error.

### 4, `agri_0_1858.jpeg` (kept: 1 crop; the 4 viewed copies: weed)
- Seen: narrow lance-shaped leaves with a pale, granular surface, a cluster of small buds at the tip, holes in
  leaves. Its look resembles goosefoot-like plants; that is a resemblance, not an identification.
- Judgement: **likely not sesame (likely a weed)**, confidence moderate.
- Box errors, separate from the class question: the box also contains a different small-leaved plant beneath the
  main one; surrounding plants (grass blades, compound-leaved plants) have no box. Copy `agri_0_667` boxes some
  of them as weed. Whether the compound-leaved plants are weeds or another crop cannot be told from the picture.

## Image 12, `agri_0_4002.jpeg` (kept: 9 crop)
See `second_opinion_image12.png`: green = existing boxes (numbered), yellow = plants without a box (lettered).

**Class:** undetermined for every plant. They are seedlings a few tens of pixels wide, some strongly lit.
Most have paired oval leaves; some (for example in boxes 1 and 4) look narrower. That may be a second kind of
plant or only the viewing angle. Do not treat them all as sesame on this evidence.

| Box | Plants inside (visual count) | Box problem |
|---|---|---|
| 1 | 3 | one box round several plants |
| 2 | about 3, overlapping | one box round several plants |
| 3 | 3 | one box round several plants |
| 4 | 1 | none seen |
| 5 | 1 | none seen |
| 6 | 3 (one very small) | one box round several plants |
| 7 | 2 | one box round two plants |
| 8 | 1 | none seen |
| 9 | 1 | none seen |

**Plants without a box** (approximate centre in the 512x512 original, x,y):
A 245,10 · B 423,10 · C 398,47 · D 480,57 · E 470,148 · F 498,165 · G 242,178 · H 7,150 · I 5,277 ·
J 155,372 · K 233,400 · L 183,482 · M 403,370 · N 455,427 · O 110,503 · P 10,498 · Q 348,497 · R 473,503
(A-R, 18 places; some hold more than one plant, several are cut off by the edge). S 88,132 is a speck that may
be a tiny seedling. Other specks may exist.

**What the copies show:** `agri_0_1852` has 13 crop + 1 weed boxes, including C, D (the weed box), E, M and N.
`agri_0_7468` (the photo rotated) has 8 boxes, all **weed**. The publisher's annotations disagree with each other
on both class and box layout.

## Summary
| File | Current label | Likely issue | Confidence | Recommended human action |
|---|---|---|---|---|
| `agri_0_3564.jpeg` (10, train) | 1 weed | wrong class: likely sesame | moderate | Confirm with someone who knows sesame; if confirmed, relabel to crop |
| `agri_0_3669.jpeg` (11, train) | 1 weed | wrong class: likely sesame; edge plants unboxed | moderate | Confirm; if confirmed, relabel to crop, or exclude if the unboxed edge plants matter |
| `agri_0_6339.jpeg` (32, val) | 1 weed | class cannot be settled | low | Ask an agronomist; if still unsure, exclude |
| `agri_0_1858.jpeg` (4, train) | 1 crop | likely wrong class; neighbouring plants unboxed | moderate | Exclude (relabelling alone leaves the unboxed plants) |
| `agri_0_4002.jpeg` (12, train) | 9 crop | grouped boxes, many plants unboxed (high); class unknown (low) | high (boxes), low (class) | Exclude; fixing it means re-boxing and identifying about 35 seedlings |

Excluding or relabelling 32 changes the validation set, so later validation scores would not compare directly
with earlier ones.
