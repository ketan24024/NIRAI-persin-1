"""Read-only audit of a YOLO-layout dataset (split/images, split/labels). Writes a JSON summary.

Usage: python -I scripts/audit_dataset.py <dataset_dir> <out.json> [existing_raw_dir]
"""
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def md(b):
    return hashlib.sha256(b).hexdigest()


def source_name(p):
    return re.split(r"\.rf\.", p.name)[0]


def main(root, out, existing=None):
    root = Path(root)
    r = {"splits": {}, "unreadable": [], "missing_label": [], "orphan_label": [], "bad_lines": []}
    file_h, pix_h, srcs = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(set)
    formats, sizes, fields, both_src = collections.Counter(), collections.Counter(), collections.Counter(), {}
    for split in ("train", "valid", "test"):
        imgs = sorted((root / split / "images").iterdir())
        labs = {p.stem: p for p in (root / split / "labels").glob("*.txt")}
        s = collections.Counter(images=len(imgs), labels=len(labs))
        r["orphan_label"] += sorted(set(labs) - {p.stem for p in imgs})
        for p in imgs:
            data = p.read_bytes()
            try:
                with Image.open(p) as im:
                    fmt = im.format
                    im.load()
                pix = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                assert pix is not None
            except Exception as e:
                r["unreadable"].append(f"{split}/{p.name}: {type(e).__name__}")
                continue
            formats[fmt] += 1
            sizes[f"{pix.shape[1]}x{pix.shape[0]}"] += 1
            rel = f"{split}/{p.name}"
            file_h[md(data)].append(rel)
            pix_h[md(pix.tobytes())].append(rel)
            srcs[source_name(p)].add(split)
            lab = labs.get(p.stem)
            if lab is None:
                r["missing_label"].append(rel)
                continue
            present, seen = set(), set()
            for line in lab.read_text().splitlines():
                v = line.split()
                if not v:
                    continue
                fields[len(v)] += 1
                try:
                    c, xs = int(v[0]), [float(x) for x in v[1:]]
                    assert len(xs) >= 4 and all(-1e-6 <= x <= 1 + 1e-6 for x in xs)
                except Exception:
                    r["bad_lines"].append(f"{rel}: {line[:80]}")
                    continue
                if line in seen:
                    s["repeated_lines"] += 1
                seen.add(line)
                present.add(c)
                s[f"boxes_class_{c}"] += 1
                if len(xs) == 4:
                    w, h = xs[2], xs[3]
                    s["boxes_under_1pct"] += w * h < 0.01
                    s["zero_size_boxes"] += w <= 0 or h <= 0
            key = "+".join(map(str, sorted(present))) or "none"
            s[f"images_with_{key}"] += 1
            if len(present) > 1:
                both_src[source_name(p)] = split
        r["splits"][split] = dict(s)
    r["formats"], r["sizes"], r["fields_per_label_line"] = dict(formats), dict(sizes), dict(fields)
    r["exact_file_duplicate_sets"] = sum(len(v) > 1 for v in file_h.values())
    r["exact_pixel_duplicate_sets"] = sum(len(v) > 1 for v in pix_h.values())
    r["source_photos"] = len(srcs)
    r["source_photos_in_more_than_one_split"] = sum(len(v) > 1 for v in srcs.values())
    r["copies_per_source"] = dict(sorted(collections.Counter(collections.Counter(
        source_name(Path(x)) for v in file_h.values() for x in v).values()).items()))
    r["source_photos_with_both_classes"] = len(both_src)
    r["source_name_prefixes"] = dict(collections.Counter(re.sub(r"\d.*", "", n) for n in srcs).most_common(10))
    dates = sorted(m.group(1) for n in srcs for m in [re.search(r"(20\d{6})", n)] if m)
    r["dates_in_names"] = dict(collections.Counter(dates))
    if existing:
        ex = sorted(p for p in Path(existing).iterdir() if p.suffix.lower() in (".jpeg", ".jpg", ".png"))
        ex_f = {md(p.read_bytes()) for p in ex}
        ex_p = {md(cv2.imread(str(p)).tobytes()) for p in ex}
        r["shared_with_existing"] = {"existing_images": len(ex), "identical_files": len(ex_f & set(file_h)),
                                     "identical_pixels": len(ex_p & set(pix_h))}
    Path(out).write_text(json.dumps(r, indent=1))
    for k in ("unreadable", "missing_label", "orphan_label", "bad_lines"):
        r[k] = [len(r[k])] + r[k][:5]
    print(json.dumps(r))


if __name__ == "__main__":
    main(*sys.argv[1:])
