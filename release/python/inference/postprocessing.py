"""Decode raw YOLO output, filter, run NMS, map to original pixels and serialise.

Raw output: array (4 + num_classes) x N. Rows 0..3 are cx, cy, w, h in LETTERBOXED INPUT PIXELS;
the remaining rows are per-class scores already in 0..1.
"""
import numpy as np

COORDINATE_SPACE = "original_image_pixels"


def iou_matrix(a, b):
    a, b = np.asarray(a, float).reshape(-1, 4), np.asarray(b, float).reshape(-1, 4)
    lt = np.maximum(a[:, None, :2], b[None, :, :2])
    rb = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.prod(np.clip(rb - lt, 0, None), axis=2)
    area_a = np.prod(a[:, 2:] - a[:, :2], axis=1)
    area_b = np.prod(b[:, 2:] - b[:, :2], axis=1)
    union = area_a[:, None] + area_b[None, :] - inter
    return np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)


def nms(boxes, scores, iou_thr):
    order = np.argsort(-scores, kind="stable")
    keep = []
    while order.size:
        i, order = order[0], order[1:]
        keep.append(int(i))
        if order.size:
            order = order[iou_matrix(boxes[i], boxes[order])[0] <= iou_thr]
    return keep


def unletterbox(boxes, meta):
    out = np.asarray(boxes, float).reshape(-1, 4).copy()
    out[:, [0, 2]] = np.clip((out[:, [0, 2]] - meta.pad_x) / meta.scale, 0, meta.width)
    out[:, [1, 3]] = np.clip((out[:, [1, 3]] - meta.pad_y) / meta.scale, 0, meta.height)
    return out


def decode(raw, meta, class_names, conf, nms_iou=0.45, max_detections=100):
    """conf: {class_name: threshold}. NMS is per class, so crop and weed boxes may overlap."""
    raw = np.asarray(raw, float)
    if raw.ndim == 3:
        raw = raw[0]
    if raw.ndim != 2 or raw.shape[0] != 4 + len(class_names):
        raise ValueError(f"model output shape {raw.shape} does not match {len(class_names)} classes")
    scores = raw[4:]
    cls = scores.argmax(0)
    best = scores[cls, np.arange(scores.shape[1])]
    thr = np.array([conf[n] for n in class_names])[cls]
    idx = np.flatnonzero(np.isfinite(best) & np.isfinite(raw[:4]).all(0) & (best >= thr))
    cx, cy, w, h = raw[:4, idx]
    boxes = np.stack([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 1)
    cls, best = cls[idx], best[idx]
    found = []
    for c in range(len(class_names)):
        m = np.flatnonzero(cls == c)
        for k in nms(boxes[m], best[m], nms_iou):
            i = m[k]
            x1, y1, x2, y2 = unletterbox(boxes[i], meta)[0]
            if x2 - x1 < 1 or y2 - y1 < 1:
                continue
            found.append({"class_id": c, "class_name": class_names[c],
                          "confidence": round(float(best[i]), 4),
                          "bbox_xyxy": [round(float(v), 1) for v in (x1, y1, x2, y2)]})
    found.sort(key=lambda d: -d["confidence"])
    return found[:max_detections]


def serialize(frame_id, timestamp_ms, meta, detections):
    return {"frame_id": frame_id, "timestamp_ms": timestamp_ms,
            "image_width": meta.width, "image_height": meta.height,
            "coordinate_space": COORDINATE_SPACE, "detections": detections}
