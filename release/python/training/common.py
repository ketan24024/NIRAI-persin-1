"""Shared helpers: paths, YAML, YOLO label parsing."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]          # ai_engine/
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def class_names():
    c = load_yaml(ROOT / "configs" / "class_mapping.yaml")["classes"]
    return [c[i] for i in sorted(c)]


def parse_label(path, nc):
    """Return (rows, errors). A row is (class_id, cx, cy, w, h), normalised to 0..1."""
    rows, errors = [], []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        p = line.split()
        if len(p) != 5:
            errors.append(f"line {n}: expected 5 fields, got {len(p)}")
            continue
        try:
            c = int(p[0])
            x, y, w, h = map(float, p[1:])
        except ValueError:
            errors.append(f"line {n}: non-numeric value")
            continue
        if not 0 <= c < nc:
            errors.append(f"line {n}: class id {c} outside 0..{nc - 1}")
        elif not (0 < w <= 1 and 0 < h <= 1 and 0 <= x <= 1 and 0 <= y <= 1):
            errors.append(f"line {n}: box values outside 0..1")
        elif min(x - w / 2, y - h / 2) < -0.01 or max(x + w / 2, y + h / 2) > 1.01:
            errors.append(f"line {n}: box extends outside the image")
        else:
            rows.append((c, x, y, w, h))
    return rows, errors


def list_images(folder):
    return sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in IMAGE_EXTS)


def resolve_data_yaml(data_yaml, out_dir):
    """Ultralytics resolves relative dataset paths unpredictably, so write an absolute copy."""
    d = load_yaml(data_yaml)
    p = Path(d["path"])
    d["path"] = str(p if p.is_absolute() else (ROOT / p).resolve())
    if not (Path(d["path"]) / d["train"]).is_dir():
        raise FileNotFoundError(f"Dataset not prepared: {d['path']} (run training.prepare_dataset first)")
    out = Path(out_dir) / "data.resolved.yaml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(d, sort_keys=False))
    return out


def synthetic_dataset(root, n=12, size=160, seed=0):
    """SYNTHETIC fixtures (coloured shapes, not plants) for pipeline tests only."""
    import cv2
    import numpy as np
    rng = np.random.default_rng(seed)
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        im = np.full((size, size, 3), (60, 90, 120), np.uint8)
        im = cv2.add(im, rng.integers(0, 30, im.shape, dtype=np.uint8))
        c = i % 2
        x, y = rng.integers(40, size - 40, 2)
        r = int(rng.integers(12, 30))
        if c == 0:
            cv2.circle(im, (int(x), int(y)), r, (40, 180, 40), -1)
        else:
            cv2.rectangle(im, (int(x) - r, int(y) - r), (int(x) + r, int(y) + r), (30, 130, 90), -1)
        cv2.imwrite(str(root / f"synthetic_{i:03d}.png"), im)
        (root / f"synthetic_{i:03d}.txt").write_text(f"{c} {x / size} {y / size} {2 * r / size} {2 * r / size}\n")
    return root
