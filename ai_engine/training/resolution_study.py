"""How input resolution, frame shape and resize filter change detections. Simulation on the labelled images.

  python -m training.resolution_study        # run from ai_engine/; uses releases/0.2.0 and data v2

The release is only read. The source photos are 512 or 640 px, so larger sizes add pixels but no detail,
and nothing here replaces a test with the real camera. Writes reports/phase4/resolution_study.md.
"""
import cv2

from inference.predictor import Predictor
from training.common import ROOT
from training.evaluate import load_split, score

RELEASE = ROOT / "releases" / "0.2.0"


def resized(size, interp=None):
    def f(im):
        how = interp if interp is not None else (cv2.INTER_AREA if size < im.shape[0] else cv2.INTER_LINEAR)
        return cv2.resize(im, (size, size), interpolation=how)
    return f


def then_area_416(size):
    """Capture at `size`, then shrink to 416 with area averaging before the model's own preprocessing."""
    return lambda im: cv2.resize(resized(size, cv2.INTER_LINEAR)(im), (416, 416), interpolation=cv2.INTER_AREA)


def four_by_three(im):
    """The same view inside a 4:3 frame with grey sides: what letterboxing a full 4:3 picture does to size."""
    h = im.shape[0]
    side = (round(h * 4 / 3) - h) // 2
    return cv2.copyMakeBorder(im, 0, 0, side, side, cv2.BORDER_CONSTANT, value=(114, 114, 114))


# name -> (transform of the image, horizontal offset factor of the ground truth as a fraction of height)
CONDITIONS = {
    "as stored (512/640), release preprocessing": (lambda im: im, 0),
    "320 square": (resized(320), 0),
    "416 square": (resized(416), 0),
    "480 square": (resized(480), 0),
    "640 square": (resized(640), 0),
    "1280 square, bilinear to 416": (resized(1280, cv2.INTER_LINEAR), 0),
    "1280 square, area to 416": (then_area_416(1280), 0),
    "4:3 frame, not cropped": (four_by_three, 1 / 6),
}


def apply(samples, transform, offset):
    out = []
    for path, im, truth in samples:
        new = transform(im)
        scale = new.shape[0] / im.shape[0]
        dx = round(offset * im.shape[0]) if offset else 0
        out.append((path, new, [(c, [(x1 + dx) * scale, y1 * scale, (x2 + dx) * scale, y2 * scale])
                                for c, (x1, y1, x2, y2) in truth]))
    return out


def main():
    predictor = Predictor(RELEASE / "weights" / "best.pt", config=RELEASE / "config" / "inference.yaml")
    lines = ["# Resolution study (simulation)", "", "Model and thresholds: release 0.2.0.",
             "Matching IoU 0.5. Thresholds are unchanged in every row.", ""]
    for split in ("val", "test"):
        samples = load_split(ROOT / "configs" / "data.yaml", split)
        lines += [f"## {split} ({len(samples)} images)", "",
                  "| Input | crop P | crop R | weed P | weed R | crop-as-weed | boxes |", "|---|---|---|---|---|---|---|"]
        for name, (transform, offset) in CONDITIONS.items():
            data = apply(samples, transform, offset)
            results = [predictor.predict(im, p.stem) for p, im, _ in data]
            s = score(data, results)
            c, w = s["per_class"]["crop"], s["per_class"]["weed"]
            lines.append(f"| {name} | {c['precision']} | {c['recall']} | {w['precision']} | {w['recall']} | "
                         f"{s['crop_as_weed']} | {sum(len(r['detections']) for r in results)} |")
        lines.append("")
    out = ROOT / "reports" / "phase4"
    out.mkdir(parents=True, exist_ok=True)
    (out / "resolution_study.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
