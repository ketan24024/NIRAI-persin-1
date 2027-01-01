"""Write reports/dataset_report.md for a processed dataset.

Usage: python -m training.dataset_statistics data/processed/v1
"""
import argparse
import json
from pathlib import Path

import cv2

from training.common import ROOT, class_names, list_images, parse_label
from training.validate_dataset import label_path


def statistics(dataset):
    names, out = class_names(), {}
    for split in ("train", "val", "test"):
        s = {"images": 0, "boxes": [0] * len(names), "both_classes": 0, "no_box": 0,
             "small_boxes": 0, "brightness": 0.0}
        for p in list_images(Path(dataset) / "images" / split):
            rows, _ = parse_label(label_path(p), len(names))
            s["images"] += 1
            for r in rows:
                s["boxes"][r[0]] += 1
                s["small_boxes"] += r[3] * r[4] < 0.01
            s["both_classes"] += len({r[0] for r in rows}) > 1
            s["no_box"] += not rows
            s["brightness"] += float(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE).mean())
        s["brightness"] = round(s["brightness"] / max(s["images"], 1), 1)
        out[split] = s
    return out


def to_markdown(stats, info):
    names = class_names()
    lines = ["# Dataset report", "",
             f"- Dataset version: `{info['dataset_version']}`  (seed {info['seed']}, ratios {info['ratios']})",
             f"- Usable input images: {info['input_images']}; skipped: {len(info['skipped'])}",
             f"- Independent near-duplicate groups: **{info['duplicate_groups']}**",
             f"- Group size histogram (size: number of groups): {info['group_size_histogram']}",
             "", "| Split | Images | " + " | ".join(f"{n} boxes" for n in names)
             + " | Images with both classes | Images with no box | Boxes under 1% of image | Mean brightness |",
             "|" + "---|" * (6 + len(names))]
    for split, s in stats.items():
        lines.append(f"| {split} | {s['images']} | " + " | ".join(map(str, s["boxes"]))
                     + f" | {s['both_classes']} | {s['no_box']} | {s['small_boxes']} | {s['brightness']} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dataset")
    ap.add_argument("--out", default=ROOT / "reports" / "dataset_report.md")
    a = ap.parse_args()
    info = json.loads((Path(a.dataset) / "dataset_info.json").read_text())
    md = to_markdown(statistics(a.dataset), info)
    Path(a.out).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
