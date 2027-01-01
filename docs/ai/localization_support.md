# Localization support for Person 4 (P1-08)

| Item | Convention |
|---|---|
| Image size | `image_width`, `image_height` of the frame given to the model |
| Origin | Top-left; x right, y down |
| Box | `bbox_xyxy` = [x_min, y_min, x_max, y_max] in original frame pixels |
| Orientation | Model assumes the frame is upright; rotation/mirroring done by the app must be recorded |
| Frame id / time | Supplied by the caller and echoed back; `timestamp_ms` should be capture or receipt time (team to decide) |
| Confidence | Uncalibrated model score 0..1 |

## Letterbox (already undone in the output)
`scale = min(416/W, 416/H)`, `new = round(W*scale) x round(H*scale)`, `pad = (416-new)//2`, fill 114.
`original = (model_px - pad) / scale`, then clip to the frame.

## A box centre is NOT a ground position
No depth, distance or ground coordinate is produced. A weed's box centre is often not where its stem meets
the soil. To get positions, after the camera is rigidly mounted:
1. Calibrate intrinsics and lens distortion (checkerboard, `cv2.calibrateCamera`) at the streaming resolution.
2. Measure the camera-to-ground relationship (ground homography from 4+ measured marks on flat soil).
3. Verify error with marks not used for fitting; record it. Recalibrate if the mount moves.
Uneven ground and plant height break the flat-plane assumption. No calibration exists yet.

## Person 4 should
- Reject stale frames using `frame_id`/`timestamp_ms`; the model cannot judge freshness.
- Treat an error from the model as **unknown**, never as "no weeds".
- Apply crop clearance with margin: crops can be missed (see the evaluation report).
