"""Verify the combined dataset (v2) and write its statistics, annotation review list and test review sample.

  python -m training.verify_combined        # run from ai_engine/ after build_combined

Sources and labels are only read. Outputs go to reports/v2/ and data/versions/.
Exit code 1 if any check fails.
"""
import collections
import csv
import hashlib
import json
import sys

import cv2
import numpy as np

from training.build_combined import FIGSHARE, KAGGLE, MANIFEST, OUT
from training.common import ROOT, parse_label
from training.validate_dataset import label_path, validate_image

REPORT = ROOT / "reports" / "v2"
SPLITS = ("train", "val", "test")
ROOTS = {"sesame_cc0": KAGGLE, "figshare_sesame": FIGSHARE}
SHORT = {"sesame_cc0": "kaggle", "figshare_sesame": "figshare"}
ORIGINALS = {ROOT / "data" / "raw" / "sesame_cc0.zip":
             "765c6ae7eff32db82e40d1a94cbd09673d118c94307a07bf3134bcb9536b7ae5",
             ROOT / "data" / "raw" / "figshare_sesame" / "owndataset1.zip":
             "99422d591265857e95354c8a5c5e8c34989e71de62952f010b49540f7cc5cec0"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    w = max(0.0, min(ax + aw / 2, bx + bw / 2) - max(ax - aw / 2, bx - bw / 2))
    h = max(0.0, min(ay + ah / 2, by + bh / 2) - max(ay - ah / 2, by - bh / 2))
    return w * h / (aw * ah + bw * bh - w * h) if w and h else 0.0


def built_path(r):
    return OUT / "images" / r["split"] / f"{r['source']}__{(ROOTS[r['source']] / r['file']).stem}" \
                                        f"{(ROOTS[r['source']] / r['file']).suffix.lower()}"


def main():
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    kept = [r for r in rows if r["status"] == "keep"]
    checks, review = {}, []

    bad_image, bad_label, changed = [], [], []
    for r in kept:
        src, dst = ROOTS[r["source"]] / r["file"], built_path(r)
        if not dst.exists() or sha(dst) != r["sha256"] or sha(src) != r["sha256"] \
                or label_path(dst).read_bytes() != label_path(src).read_bytes():
            changed.append(r["file"])
            continue
        _, err = validate_image(dst)
        boxes, errs = parse_label(label_path(dst), 2)
        if err:
            bad_image.append(r["file"])
        if errs or not boxes:
            bad_label.append(r["file"])
        r["boxes"] = boxes
    built = [p for s in SPLITS for p in (OUT / "images" / s).glob("*")]
    scenes = collections.defaultdict(set)
    for r in kept:
        scenes[r["scene"]].add(r["split"])
    hashes = [r["sha256"] for r in kept]
    checks["images_decode"] = not bad_image
    checks["labels_valid_and_non_empty"] = not bad_label
    checks["copies_identical_to_sources"] = not changed
    checks["no_extra_or_missing_images"] = len(built) == len(kept)
    checks["no_exact_duplicates"] = len(hashes) == len(set(hashes))
    checks["no_scene_in_two_splits"] = all(len(s) == 1 for s in scenes.values())
    present = {p: sha(p) == h for p, h in ORIGINALS.items() if p.exists()}
    checks["original_zips_unchanged"] = len(present) == len(ORIGINALS) and all(present.values())

    # Annotation review list: flags for a person to look at. Nothing is edited.
    by_key = {(r["source"], r["file"].split("/")[-1]): r for r in rows}
    for r in kept:
        b = r.get("boxes", [])
        notes = []
        tiny = sum(1 for x in b if x[3] * x[4] < 0.001)
        if tiny:
            notes.append(f"{tiny} box(es) under 0.1% of the image")
        for i, x in enumerate(b):
            for y in b[i + 1:]:
                v = iou(x[1:], y[1:])
                if x[0] != y[0] and v > 0.5:
                    notes.append(f"crop and weed boxes overlap (IoU {v:.2f})")
                elif x[0] == y[0] and v > 0.85:
                    notes.append(f"two same-class boxes almost identical (IoU {v:.2f})")
        if notes:
            review.append([r["split"], r["source"], r["file"], "; ".join(sorted(set(notes)))])
    disagree = collections.defaultdict(list)
    for r in rows:
        if r["status"] == "keep" or not r["duplicate_of"]:
            continue
        k = by_key.get((r["source"], r["duplicate_of"]))
        if k and (int(r["crop_boxes"]) > 0, int(r["weed_boxes"]) > 0) != \
                 (int(k["crop_boxes"]) > 0, int(k["weed_boxes"]) > 0):
            disagree[(k["source"], k["file"])].append(r["file"].split("/")[-1])
    for (source, file), others in disagree.items():
        k = by_key[(source, file.split("/")[-1])]
        review.append([k["split"], source, file,
                       f"{len(others)} removed copy(ies) have different classes labelled (may be cropping "
                       f"by augmentation, or a label error), e.g. {others[0]}"])
    review.sort()
    with open(ROOT / "data" / "versions" / "v2_annotation_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["split", "source", "file", "reason"])
        w.writerows(review)

    # Test review sample: every test image with its boxes drawn, plus a checklist to fill in.
    REPORT.mkdir(parents=True, exist_ok=True)
    sheets = REPORT / "test_review"
    sheets.mkdir(exist_ok=True)
    test = sorted((r for r in kept if r["split"] == "test"), key=lambda r: built_path(r).name)
    tiles = []
    for n, r in enumerate(test, 1):
        im = cv2.resize(cv2.imread(str(built_path(r))), (420, 420), interpolation=cv2.INTER_AREA)
        for c, x, y, bw, bh in r.get("boxes", []):
            color = (0, 200, 0) if c == 0 else (0, 0, 255)
            p1 = (int((x - bw / 2) * 420), int((y - bh / 2) * 420))
            cv2.rectangle(im, p1, (int((x + bw / 2) * 420), int((y + bh / 2) * 420)), color, 2)
        cv2.rectangle(im, (0, 0), (62, 30), (0, 0, 0), -1)
        cv2.putText(im, str(n), (5, 23), 0, 0.7, (255, 255, 255), 2)
        tiles.append(cv2.copyMakeBorder(im, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    for i in range(0, len(tiles), 12):
        group = tiles[i:i + 12] + [np.zeros_like(tiles[0])] * (12 - len(tiles[i:i + 12]))
        cv2.imwrite(str(sheets / f"sheet_{i // 12 + 1:02d}.jpg"),
                    np.vstack([np.hstack(group[j:j + 4]) for j in range(0, 12, 4)]))
    with open(sheets / "checklist.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["number", "file", "source", "crop_boxes", "weed_boxes", "labels_ok (y/n)", "notes"])
        for n, r in enumerate(test, 1):
            w.writerow([n, built_path(r).name, SHORT[r["source"]], r["crop_boxes"], r["weed_boxes"], "", ""])

    info = json.loads((OUT / "dataset_info.json").read_text())
    lines = [f"# Combined dataset v2 (version {info['dataset_version']})", "",
             "Generated by `python -m training.verify_combined`. Green = crop, red = weed on the review sheets.", "",
             "## Duplicate removal", "", "| Source | Images in | Kept | Exact duplicate | Near duplicate |",
             "|---|---|---|---|---|"]
    for s in ROOTS:
        c = collections.Counter(r["status"] for r in rows if r["source"] == s)
        lines.append(f"| {SHORT[s]} | {sum(c.values())} | {c['keep']} | {c['exact_duplicate']} | "
                     f"{c['near_duplicate']} |")
    lines += ["", "## Splits", "", "| Split | Images | Scenes | Kaggle | Figshare | Crop boxes | Weed boxes | "
              "Both classes | Crop only | Weed only |", "|---|" + "---|" * 9]
    for s in SPLITS:
        x = [r for r in kept if r["split"] == s]
        cr, wd = [int(r["crop_boxes"]) for r in x], [int(r["weed_boxes"]) for r in x]
        src = collections.Counter(r["source"] for r in x)
        lines.append(f"| {s} | {len(x)} | {len({r['scene'] for r in x})} | {src['sesame_cc0']} | "
                     f"{src['figshare_sesame']} | {sum(cr)} | {sum(wd)} | "
                     f"{sum(1 for a, b in zip(cr, wd) if a and b)} | {sum(1 for a, b in zip(cr, wd) if a and not b)} | "
                     f"{sum(1 for a, b in zip(cr, wd) if b and not a)} |")
    lines += ["", "## Checks", "", "| Check | Result |", "|---|---|"]
    lines += [f"| {k} | {'PASS' if v else 'FAIL'} |" for k, v in checks.items()]
    lines += ["", f"Annotation review list: {len(review)} entries in `data/versions/v2_annotation_review.csv`.",
              f"Test review sample: {len(test)} images in `reports/v2/test_review/`.",
              "The automated checks cannot tell whether a box has the right class or whether a plant is unlabelled."]
    (REPORT / "dataset_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if not all(checks.values()):
        print("FAILED", bad_image[:5], bad_label[:5], changed[:5])
        sys.exit(1)


if __name__ == "__main__":
    main()
