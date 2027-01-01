# Android runtime verification (for Person 2)

Goal: show that the phone gives the same detections as the PC. **Not yet done on any Android device.**

## Take from `ai_engine/releases/0.2.0/`
| File | Use |
|---|---|
| `mobile/nirai.tflite` (10.6 MB, float32) | model |
| `labels.txt` | `crop` = 0, `weed` = 1 |
| `config/inference.yaml` | crop 0.40, weed 0.55, NMS IoU 0.45, max 100 |
| `python/tests/regression/images/` | 11 test images |
| `evidence/parity_expected.json` | 41 expected detections for those images |

Tensor shapes read from the model on PC: input `[1, 3, 416, 416]` float32 (**channels first**, not the usual
Android image layout); output `[1, 6, 3549]` float32 = `cx, cy, w, h, score_crop, score_weed` with boxes
normalised to about 0..1 (multiply by 416). Values slightly above 1 occur.

Preprocessing and decoding rules: `MODEL_INTEGRATION_README.md`. Reference code: `python/inference/`.

## Steps
1. Verify the copied model: SHA-256 must equal the value for `mobile/nirai.tflite` in `manifest.json`.
2. Load it with LiteRT on CPU (no GPU or NNAPI delegate yet). Log both tensor shapes and compare with above.
3. Put the 11 images in the app's test assets **without re-saving or resizing them**.
4. Decode each to RGB without scaling (`BitmapFactory.Options.inScaled = false`), letterbox to 416
   (bilinear, centred, pad 114), divide by 255, write as all R, then all G, then all B.
5. Decode, apply per-class thresholds and per-class NMS, map back to original pixels.
6. Compare with `parity_expected.json`. Pass per image: same number of detections and classes, IoU >= 0.95,
   confidence within 0.02. Image decoders and resize filters differ, so record every mismatch rather than
   loosening the limits silently. A detection near its threshold may appear or disappear.
7. `crop_near_weed.jpg` is 1024x512: it checks the padding offset. Get this one right first.
8. Then add acceleration (if wanted) and repeat step 6.

## If results differ
| Symptom | Likely cause |
|---|---|
| Nothing detected, or nonsense | channels-last buffer, or BGR, or values not divided by 255 |
| Boxes tiny, in the top-left | normalised boxes not multiplied by 416 |
| Boxes shifted on the wide image only | padding offset not subtracted |
| Small confidence differences | resize filter or JPEG decoder |

## Record and send back
Phone model, Android version, LiteRT version, CPU threads; per-image pass/fail; load time; median and 95th
percentile time over 50 frames (preprocessing to final boxes); any mismatch.

## Camera resolution
On PC, 2 of the 11 images gave a different number of detections after 2x enlargement. Test the real camera
resolution early and keep it fixed.
