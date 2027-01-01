# Final similarity review of dataset v2.2 (2026-12-27)

Reviewer: Claude (AI), not a botanist. Read-only: no image, label, dataset or release was changed.

## Summary
- Exact duplicates: none (no two files are byte- or pixel-identical).
- Mirrored duplicates of one shot: **3 pairs** (1, 9, 10).
- Different views of the same scene: **12 pairs**; several of these also have one side mirrored or rotated.
- Genuinely different scenes: none.
- Class conflict on the same plant: **pair 8**. Boxes missing on one side: pairs 1, 2, 5, 10, 14, 15.
- Recommendations: retain both 6 (2, 3, 6, 7, 12, 13); exclude one 3 (1, 9, 10); needs human review 6 (4, 5, 8, 11, 14, 15).

| Pair | Split | Score | Type | Recommendation |
|---|---|---|---|---|
| 1 | train | 0.969 | mirrored / rotated duplicate | Exclude one |
| 2 | train | 0.897 | different views of the same scene | Retain both |
| 3 | val | 0.888 | different views of the same scene | Retain both |
| 4 | test | 0.888 | different views of the same scene | Needs human review |
| 5 | train | 0.883 | different views of the same scene | Needs human review |
| 6 | test | 0.880 | different views of the same scene | Retain both |
| 7 | train | 0.870 | different views of the same scene | Retain both |
| 8 | train | 0.870 | different views of the same scene | Needs human review |
| 9 | val | 0.864 | mirrored / rotated duplicate | Exclude one |
| 10 | train | 0.847 | mirrored / rotated duplicate | Exclude one |
| 11 | train | 0.845 | different views of the same scene | Needs human review |
| 12 | train | 0.822 | different views of the same scene | Retain both |
| 13 | train | 0.818 | different views of the same scene | Retain both |
| 14 | test | 0.812 | different views of the same scene | Needs human review |
| 15 | train | 0.800 | different views of the same scene | Needs human review |

## Pair 1: agri_0_3720 and agri_0_5786 (0.969)
b is a top-to-bottom flip of a. After the flip is undone, median displacement is 0.76 px and 90% of textured pixels move under 0.8 px, so this is one photograph used twice.
Both are labelled all crop, so there is no contradiction; the effect is that one scene gets double weight in training.
The boxes are not mirror images of each other: the two copies were annotated with different groupings, and each leaves seedlings unboxed.
It scores above the 0.90 cut-off but survived v2. From reading `build_combined.py`, the likely cause is that its second scene pass merges groups after near-duplicates have been removed, so images from merged groups are never compared. This was not confirmed by a test.

## Test pairs (4, 6, 14) and evaluation independence
- All six images are in test, so these pairs are not train/test leakage.
- None is a pixel duplicate, but each pair shows the same plants twice (6 and 14 with one side mirrored). The two results in a pair are correlated: a hit or a miss tends to count twice.
- The six images hold 8 of the 96 crop boxes and 7 of the 58 weed boxes in test.
- More broadly, the manifest puts the 86 test images in 60 scene groups, so test is closer to 60 independent scenes than 86 samples. Treat small score differences with caution.
- Pairs 4 and 14 also have missing boxes. A correct detection of an unboxed plant is counted as a false positive.
- Recommendation: keep the test set frozen. If useful later, also report a second score that keeps one image per scene group, next to the official one.

## Pairs

### Pair 1 (train, 0.969)
- a: `agri_0_3720.jpeg` (10 crop, 0 weed)
- b: `agri_0_5786.jpeg` (10 crop, 0 weed)
- Type: **mirrored / rotated duplicate**, confidence high. A flipped top to bottom is b; plants and ground coincide.
- Measured: residual displacement median 0.76 px, 90th percentile 0.79 px.
- Annotations: Both all crop (10 / 10). Box layout differs: the publisher grouped seedlings differently. 6 boxes in b have no full counterpart in a (b1, b2, b4, b7, b8, b10); every a box is covered in b.
- Flags: No class conflict. Seedlings are unboxed in both (a rough green-patch count gives 15 in a, 9 in b).
- Recommendation: **Exclude one**. Exclude a (agri_0_3720), keep b (agri_0_5786), which boxes more of the plants. b still has unboxed seedlings.

![pair 1](final_similarity_review/pair_01.jpg)

### Pair 2 (train, 0.897)
- a: `IMG20230423064919_jpg.rf.b6849f0980fa1577f548ec1a93c18007.jpg` (1 crop, 3 weed)
- b: `IMG20230423065208_jpg.rf.4fd14ba2e905ae22f2d53d00caa70145.jpg` (1 crop, 6 weed)
- Type: **different views of the same scene**, confidence high. Turned about 180 degrees and rescaled, not mirrored; leaves do not line up.
- Measured: residual displacement median 4.02 px, 90th percentile 14.19 px.
- Annotations: Main crop and weed plants agree (a1=b6 weed, a2=b2 crop, a3=b3 weed).
- Flags: b1 (grass, weed) has no own box in a; there it falls inside the crop box a2. b5 and b7 are outside a's frame.
- Recommendation: **Retain both**. Separate shots with consistent classes.

![pair 2](final_similarity_review/pair_02.jpg)

### Pair 3 (val, 0.888)
- a: `agri_0_5808.jpeg` (1 crop, 0 weed)
- b: `agri_0_7232.jpeg` (1 crop, 0 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored and turned about 90 degrees; leaf edges are offset.
- Measured: residual displacement median 1.07 px, 90th percentile 6.05 px.
- Annotations: One crop box each, matching.
- Flags: No conflict. The red-stemmed creeping plant is unboxed in both.
- Recommendation: **Retain both**. Consistent labels.

![pair 3](final_similarity_review/pair_03.jpg)

### Pair 4 (test, 0.888)
- a: `IMG_20230412_183416_jpg.rf.15ee710f3c21a40b41aabb723439d7b6.jpg` (1 crop, 1 weed)
- b: `IMG_20230412_183542_jpg.rf.7ab850e13c7d0750729470d8ffef6e80.jpg` (1 crop, 1 weed)
- Type: **different views of the same scene**, confidence moderate (could be consecutive burst frames). Same orientation, small shift; the flowering stalk has moved.
- Measured: residual displacement median 0.49 px, 90th percentile 4.36 px.
- Annotations: One crop and one weed box each, matching.
- Flags: No conflict. The large flowering plant and the grasses are unboxed in BOTH.
- Recommendation: **Needs human review**. Possible missing annotations in two test images. Keep both: the test set stays frozen.

![pair 4](final_similarity_review/pair_04.jpg)

### Pair 5 (train, 0.883)
- a: `agri_0_1771.jpeg` (1 crop, 0 weed)
- b: `agri_0_4276.jpeg` (2 crop, 0 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored and rescaled; leaf edges are offset.
- Measured: residual displacement median 1.87 px, 90th percentile 10.75 px.
- Annotations: a: 1 crop. b: 2 crop. The main plant matches.
- Flags: MISSING in a: the lower second plant, boxed as b2 in b.
- Recommendation: **Needs human review**. Decide whether a needs the second box.

![pair 5](final_similarity_review/pair_05.jpg)

### Pair 6 (test, 0.880)
- a: `IMG_20230412_180856_jpg.rf.d534aff5dec8f211bcbe032c01d42696.jpg` (2 crop, 0 weed)
- b: `IMG_20230412_182714_jpg.rf.80b0c18fc9626a26359b7a146eb3b712.jpg` (2 crop, 1 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored and turned about 173 degrees; upper leaves are offset.
- Measured: residual displacement median 0.90 px, 90th percentile 10.98 px.
- Annotations: Both crop plants match. b has one more weed box.
- Flags: b3 (weed) is outside a's frame, so it is not a missing box.
- Recommendation: **Retain both**. Consistent labels. Test pair.

![pair 6](final_similarity_review/pair_06.jpg)

### Pair 7 (train, 0.870)
- a: `agri_0_3074.jpeg` (1 crop, 0 weed)
- b: `agri_0_5666.jpeg` (1 crop, 0 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored and turned about 100 degrees; leaf edges are offset.
- Measured: residual displacement median 1.30 px, 90th percentile 13.62 px.
- Annotations: One crop box each, matching.
- Flags: No conflict. A partial leaf at the lower left is unboxed in both.
- Recommendation: **Retain both**. Consistent labels.

![pair 7](final_similarity_review/pair_07.jpg)

### Pair 8 (train, 0.870)
- a: `IMG20230423070101_jpg.rf.23c111fa1310f3d636cf70dc4295067a.jpg` (4 crop, 2 weed)
- b: `IMG20230423070220_jpg.rf.7d7b2225e10034023fcad71f58769c99.jpg` (3 crop, 0 weed)
- Type: **different views of the same scene**, confidence high. Same orientation, about 14% zoom; many leaves do not line up.
- Measured: residual displacement median 1.43 px, 90th percentile 23.56 px.
- Annotations: Main crop plant matches.
- Flags: CLASS CONFLICT: the same small plant is weed in a (a4) and crop in b (b2). a5 (weed) and a6 (crop) are outside b's frame.
- Recommendation: **Needs human review**. Someone must decide the true class. Both are training images.

![pair 8](final_similarity_review/pair_08.jpg)

### Pair 9 (val, 0.864)
- a: `IMG_20230412_183132_jpg.rf.2fef07bb14e8fe004e13ce6685a7a2cd.jpg` (2 crop, 0 weed)
- b: `IMG_20230412_183222_jpg.rf.0627762ead5ce70ecf044e404d8baef3.jpg` (2 crop, 0 weed)
- Type: **mirrored / rotated duplicate**, confidence high. A flipped left to right is b; plants and ground coincide to about 1 px.
- Measured: residual displacement median 0.25 px, 90th percentile 1.09 px.
- Annotations: Two crop boxes each, matching.
- Flags: No conflict. The grass weed at the edge is unboxed in both.
- Recommendation: **Exclude one**. Exclude b (..183222..) in a future version; labels are equivalent. This changes validation.

![pair 9](final_similarity_review/pair_09.jpg)

### Pair 10 (train, 0.847)
- a: `agri_0_2533.jpeg` (10 crop, 0 weed)
- b: `agri_0_8935.jpeg` (11 crop, 0 weed)
- Type: **mirrored / rotated duplicate**, confidence high. A flipped top to bottom is b; plants and ground coincide.
- Measured: residual displacement median 0.77 px, 90th percentile 0.95 px.
- Annotations: All crop: a has 10 boxes, b has 11. All of a matches b.
- Flags: b4 is not boxed in a. Other seedlings are unboxed in both (rough count 9 each).
- Recommendation: **Exclude one**. Exclude a (agri_0_2533), keep b (agri_0_8935), which has the extra box.

![pair 10](final_similarity_review/pair_10.jpg)

### Pair 11 (train, 0.845)
- a: `IMG20230423070522_jpg.rf.1e2e6ab7038c81e6033599c446f48581.jpg` (1 crop, 0 weed)
- b: `IMG_20230412_180644_jpg.rf.76b70f2573f9e87bae0dcdebac5af397.jpg` (4 crop, 0 weed)
- Type: **different views of the same scene**, confidence high. Mirrored; ground lines up, foliage does not.
- Measured: residual displacement median 2.51 px, 90th percentile 20.47 px.
- Annotations: All crop: a is one box round the whole row; b splits it into b1, b2 and b3.
- Flags: Inconsistent box granularity. b4 is outside a's frame. Small white-flowered plants at b's lower left are unboxed. The filenames give dates 11 days apart, yet the ground details match, so do not rely on those dates.
- Recommendation: **Needs human review**. Decide one boxing convention for plant rows.

![pair 11](final_similarity_review/pair_11.jpg)

### Pair 12 (train, 0.822)
- a: `agri_0_2278.jpeg` (1 crop, 0 weed)
- b: `agri_0_2639.jpeg` (1 crop, 0 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored and turned about 90 degrees; leaf edges are offset.
- Measured: residual displacement median 0.88 px, 90th percentile 8.42 px.
- Annotations: One crop box each, matching.
- Flags: No conflict. Neighbouring plants at the edges are unboxed in both.
- Recommendation: **Retain both**. Consistent labels.

![pair 12](final_similarity_review/pair_12.jpg)

### Pair 13 (train, 0.818)
- a: `IMG20230423064952_jpg.rf.c1d6edcdc502c2dc67aa72e88c391692.jpg` (1 crop, 0 weed)
- b: `IMG20230423065154_jpg.rf.1ec3229e6bd31d82df3a61c6919e2c12.jpg` (1 crop, 0 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored; ground lines up, leaves do not.
- Measured: residual displacement median 0.73 px, 90th percentile 17.29 px.
- Annotations: One crop box each, matching.
- Flags: No conflict. A leaf at the frame edge is unboxed.
- Recommendation: **Retain both**. Consistent labels.

![pair 13](final_similarity_review/pair_13.jpg)

### Pair 14 (test, 0.812)
- a: `IMG20230423062405_jpg.rf.7402dd2e3438ec589f44b06cc4e9326d.jpg` (1 crop, 2 weed)
- b: `IMG20230423062514_jpg.rf.c8158ffaa2513627f63f7f69f86554d8.jpg` (1 crop, 2 weed)
- Type: **different views of the same scene**, confidence moderate. Mirrored; ground lines up, plants are offset.
- Measured: residual displacement median 0.73 px, 90th percentile 5.50 px.
- Annotations: Main weed and crop plants match.
- Flags: MISSING: a3 (small weed) has no box in b; b3 (grass, weed) has no box in a.
- Recommendation: **Needs human review**. Test images: record the gaps, do not change them.

![pair 14](final_similarity_review/pair_14.jpg)

### Pair 15 (train, 0.800)
- a: `IMG20230423064936_jpg.rf.8f451842dc92fe1d3708681cc3c3a860.jpg` (3 crop, 0 weed)
- b: `IMG20230423065146_jpg.rf.aba739d19f1372a8e3c348ee3b0693f8.jpg` (3 crop, 3 weed)
- Type: **different views of the same scene**, confidence high. Mirrored and turned about 174 degrees; leaves do not line up.
- Measured: residual displacement median 1.08 px, 90th percentile 20.92 px.
- Annotations: Main crop plant matches; edge crop plants are boxed differently.
- Flags: MISSING: the small seedling b4 (weed) is unboxed in a. a2 is outside b's frame; b2 and b3 (weed) are outside a's frame.
- Recommendation: **Needs human review**. Decide whether a needs the seedling box.

![pair 15](final_similarity_review/pair_15.jpg)

## Method and limits
Each a image was mirrored if needed (SIFT matches), fitted to b with a homography, and the leftover movement measured with dense optical flow. Boxes were projected through the same fit and matched at IoU 0.5. Pairs that line up everywhere were called duplicates; pairs where parts of the scene still move were called different views. The second call is less certain where the leftover movement is small.
Unboxed plants were judged by eye and are not an exhaustive count. Only same-scene pairs scoring 0.80 or more were reviewed; mirrored copies can score lower (pair 9 is one at 0.864), so others may exist.
