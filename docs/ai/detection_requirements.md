# Detection requirements (P1-01) — version 0.1, PROVISIONAL

Persons 2 and 4 have not yet reviewed this document.

## Scope of the first prototype
- One crop: **sesame** (*Sesamum indicum*), young plants. Chosen because it is the only openly licensed
  (CC0) box dataset that could be obtained. **Confirmed for the demo by Person 1 on 2026-12-22.**
- Weed: any other green plant of the kinds present in the training data. Species are not identified.
- Daylight, camera looking down at soil. No claim of universal plant recognition, night use or other crops.

## Classes
| ID | Name | Definition | Visual cues | Examples |
|---|---|---|---|---|
| 0 | crop | A sesame plant | Broad, opposite, lance-shaped leaves with clear veins; upright central stem; older leaves may be lobed | Single young plant; two-to-six leaf stage |
| 1 | weed | Any other living plant | Grasses, spiny or finely divided leaves, rosettes, creeping mats | Grass tuft, thistle-like rosette |

## Not an object (negatives: no box)
Bare or cracked soil, stones, soil clumps, shadows, straw, dead leaves, litter, sticks, rover parts, hands.

## Ambiguous and special cases
| Case | Rule |
|---|---|
| Seedling too small to tell crop from weed | Do not guess. Mark the image `uncertain` and exclude it from training and test |
| Crop-like weed (broad opposite leaves) | Label weed only if a second reviewer agrees; otherwise exclude |
| Dry or dead weed | Label weed if still rooted and recognisably a plant; loose debris is background |
| Overlapping leaves | One box per plant around its visible tissue; boxes may overlap |
| Inseparable weed clump | One weed box. A clump touching a crop must not swallow the crop: box the crop separately |
| Partial plant at frame edge | Label if at least about 20% visible and the class is clear |
| Shadow on a plant | Box the plant, not the shadow |

## Camera assumptions (PROVISIONAL until mounted)
| Item | Assumption |
|---|---|
| Source | ESP32-CAM JPEG stream, decoded on the phone |
| View | Downward, 60-90 degrees from horizontal |
| Height | 30-60 cm above soil |
| Resolution | at least 640x480; sensor, resolution and field of view unknown |
| Orientation | Upright frame; the app applies any rotation before inference and documents it |

Training images are 512x512 close-up photos from a different camera. Expect a drop on ESP32-CAM
frames until images from the mounted camera are collected, labelled and evaluated.

## Output requirements
frame_id, timestamp_ms, image_width, image_height, coordinate_space, and per detection
class_id, class_name, confidence, bbox_xyxy (original pixels). See `ai_engine/MODEL_INTEGRATION_README.md`.

## Thresholds
Per class in `ai_engine/configs/inference.yaml`, chosen on the validation split: crop favours recall
(a missed crop is unprotected), weed favours precision (a false weed may be attacked).
Confidence is a model score, **not** a probability of being correct.
