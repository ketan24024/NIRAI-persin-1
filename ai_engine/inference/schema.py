"""Validator for the detection result (DRAFT 0.1, to be agreed with Person 4)."""
import math

from inference.postprocessing import COORDINATE_SPACE

TOP = {"frame_id", "timestamp_ms", "image_width", "image_height", "coordinate_space", "detections"}
DET = {"class_id", "class_name", "confidence", "bbox_xyxy"}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_result(r, class_names=("crop", "weed")):
    """Raise ValueError if r does not follow the contract."""
    def need(cond, msg):
        if not cond:
            raise ValueError(msg)

    need(isinstance(r, dict) and set(r) == TOP, f"top-level fields must be {sorted(TOP)}")
    need(isinstance(r["frame_id"], str) and r["frame_id"], "frame_id must be a non-empty string")
    need(r["timestamp_ms"] is None or _is_int(r["timestamp_ms"]) and r["timestamp_ms"] >= 0,
         "timestamp_ms must be a non-negative integer or null")
    w, h = r["image_width"], r["image_height"]
    need(_is_int(w) and _is_int(h) and w > 0 and h > 0, "image size must be positive integers")
    need(r["coordinate_space"] == COORDINATE_SPACE, "unknown coordinate_space")
    need(isinstance(r["detections"], list), "detections must be a list")
    for d in r["detections"]:
        need(isinstance(d, dict) and set(d) == DET, f"detection fields must be {sorted(DET)}")
        need(_is_int(d["class_id"]) and 0 <= d["class_id"] < len(class_names), "bad class_id")
        need(d["class_name"] == class_names[d["class_id"]], "class_name does not match class_id")
        c = d["confidence"]
        need(isinstance(c, float) and math.isfinite(c) and 0 <= c <= 1, "confidence must be 0..1")
        b = d["bbox_xyxy"]
        need(len(b) == 4 and 0 <= b[0] < b[2] <= w and 0 <= b[1] < b[3] <= h, f"box outside image: {b}")
    return r
