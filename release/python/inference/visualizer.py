"""Debug drawing only. Never feeds back into the machine-readable result."""
import cv2

COLOURS = {"crop": (0, 200, 0), "weed": (0, 0, 255)}


def draw(image, result, truth=None):
    """Return a copy with predictions; optional truth = [(class_name, [x1, y1, x2, y2])] in white."""
    out = image.copy()
    t = max(1, round(max(out.shape[:2]) / 300))
    for name, b in truth or []:
        p1, p2 = (int(b[0]), int(b[1])), (int(b[2]), int(b[3]))
        cv2.rectangle(out, p1, p2, (255, 255, 255), t)
        cv2.putText(out, f"GT {name}", (p1[0] + 3, p2[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    for d in result["detections"]:
        x1, y1, x2, y2 = map(int, d["bbox_xyxy"])
        c = COLOURS.get(d["class_name"], (0, 255, 255))
        cv2.rectangle(out, (x1, y1), (x2, y2), c, t)
        cv2.putText(out, f"{d['class_name']} {d['confidence']:.2f}", (x1 + 3, max(14, y1 + 16)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, c, 2)
    return out
