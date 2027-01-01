# Inference service API (PROPOSED 0.2-draft: needs agreement with Persons 2 and 4)

Start: `scripts\run_service.bat <camera stream address>` (no address = simulated camera).
Listens on `127.0.0.1:8000`. For a phone on the same Wi-Fi run, from `ai_engine`:
`python -m api --source <address> --host 0.0.0.0`. **There is no authentication**; use a trusted network only.

| Request | Returns |
|---|---|
| `GET /health` | `status` (ok/degraded), `camera_state`, `last_error`, counters and timings |
| `GET /model/info` | model version, classes, input size, thresholds |
| `GET /detections/latest` | latest result; **503** until the model has produced one |
| `GET /frame/latest.jpg` | the frame of that result; `?annotated=true` draws boxes; header `X-Frame-Id` |
| `WS /ws/detections` | `{"type":"detections",...}` per new result; `{"type":"status",...}` about once a second when idle |

Result fields: `schema_version` "0.2-draft", `model_version` "nirai-yolo11n-0.2.0", `frame_id`,
`timestamp_ms` (time the computer received the frame), `received_at` (same, ISO 8601 UTC), `image_width`,
`image_height`, `coordinate_space` "original_image_pixels", `detections[]` (`class_id` 0 crop / 1 weed,
`class_name`, `confidence`, `bbox_xyxy`), `age_ms`, `stale`.

Camera states: idle, connecting, running, disconnected, finished (a file ended), failed, stopped.

## Rules for anyone using this
- Check `stale` before showing boxes. An old result must not be shown as current.
- 503 or an empty `detections` list never means "no crops here" or "safe to act".
- A detection is not a permission to move, grip or extract anything.
- Frame ids are given by the receiver because the camera's own ids are not defined yet.
- Supported camera input: MJPEG stream (default) or repeated still JPEG (`--mode snapshot`). The real
  ESP32-CAM address and format are **not confirmed** (Person 3).
- The offline schema 0.1 (`ai_engine/contract/`) is unchanged.
