"""Build a leakage-aware train/val/test dataset in YOLO layout.

Usage:
  python -m training.prepare_dataset --source sesame_cc0=data/raw/sesame_cc0 --out data/processed/v1

Each --source is NAME=FOLDER (images with same-named .txt labels). NAME must exist in
configs/class_mapping.yaml. Optional FOLDER/groups.csv (columns: file,session) keeps all
images of one field session together. Near-duplicates are grouped automatically.

Output: OUT/{images,labels}/{train,val,test}, OUT/manifest.csv, OUT/dataset_info.json, configs/data.yaml
Train keeps every copy in a group; val and test keep ONE image per group.
An existing non-empty OUT is never overwritten.
"""
import argparse
import collections
import csv
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

from training.common import ROOT, class_names, list_images, load_yaml, parse_label
from training.dedup import find, group_images
from training.validate_dataset import label_path, validate_image


def split_groups(groups, ratios=(0.70, 0.15, 0.15), seed=42):
    """groups: {group_id: [class ids in group]}. Returns {group_id: split}, stratified by class set."""
    strata = collections.defaultdict(list)
    for gid, classes in groups.items():
        strata[tuple(sorted(set(classes)))].append(gid)
    rng, out = random.Random(seed), {}
    for key in sorted(strata):
        ids = sorted(strata[key])
        rng.shuffle(ids)
        n_val, n_test = round(len(ids) * ratios[1]), round(len(ids) * ratios[2])
        for k, gid in enumerate(ids):
            out[gid] = "val" if k < n_val else "test" if k < n_val + n_test else "train"
    return out


def collect(sources, mapping, nc):
    items, skipped = [], []
    for name, folder in sources:
        if name not in mapping:
            sys.exit(f"Source '{name}' has no class mapping in configs/class_mapping.yaml")
        sessions = {}
        gfile = Path(folder) / "groups.csv"
        if gfile.exists():
            with open(gfile, newline="", encoding="utf-8") as f:
                sessions = {r["file"]: f"{name}:{r['session']}" for r in csv.DictReader(f)}
        for p in list_images(folder):
            _, err = validate_image(p)
            lab = label_path(p)
            if err or not lab.exists():
                skipped.append((p.name, err or "missing label"))
                continue
            rows, errs = parse_label(lab, len(mapping[name]))
            unmapped = [r[0] for r in rows if r[0] not in mapping[name]]
            if errs or unmapped:
                skipped.append((p.name, "; ".join(errs) or f"unmapped class {unmapped}"))
                continue
            rows = [(mapping[name][r[0]], *r[1:]) for r in rows]
            items.append({"source": name, "path": p, "rows": rows, "session": sessions.get(p.name)})
    return items, skipped


def build(sources, out, seed=42, ratios=(0.70, 0.15, 0.15), mapping=None, data_yaml=None, log=print):
    mapping = mapping or load_yaml(ROOT / "configs" / "class_mapping.yaml")["sources"]
    names = class_names()
    out = Path(out).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty. Choose a new version folder (nothing was changed).")
    items, skipped = collect(sources, mapping, len(names))
    if not items:
        sys.exit("No usable images found. Nothing was written.")

    unique, seen = [], set()
    for it in items:                                   # drop exact duplicates
        h = hashlib.sha256(it["path"].read_bytes()).hexdigest()
        if h in seen:
            skipped.append((it["path"].name, "exact duplicate"))
            continue
        seen.add(h)
        it["sha256"] = h
        unique.append(it)
    items = unique

    parent = group_images([it["path"] for it in items], log=log)
    first = {}
    for i, it in enumerate(items):                     # merge declared field sessions
        if it["session"]:
            if it["session"] in first:
                parent[find(parent, i)] = find(parent, first[it["session"]])
            else:
                first[it["session"]] = i
    gids = [find(parent, i) for i in range(len(items))]
    groups = collections.defaultdict(list)
    for gid, it in zip(gids, items):
        groups[gid] += [r[0] for r in it["rows"]]
    split_of = split_groups(groups, ratios, seed)

    manifest, taken = [], set()
    for gid, it in zip(gids, items):
        split = split_of[gid]
        if split != "train":
            if gid in taken:
                manifest.append((it["source"], it["path"].name, gid, f"{split}-dropped-copy", it["sha256"]))
                continue
            taken.add(gid)
        stem = f"{it['source']}__{it['path'].stem}"
        img = out / "images" / split / (stem + it["path"].suffix.lower())
        lab = out / "labels" / split / (stem + ".txt")
        img.parent.mkdir(parents=True, exist_ok=True)
        lab.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(it["path"], img)
        lab.write_text("".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for c, x, y, w, h in it["rows"]))
        manifest.append((it["source"], it["path"].name, gid, split, it["sha256"]))

    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "file", "group", "split", "sha256"])
        w.writerows(manifest)
    version = hashlib.sha256("".join(sorted(f"{m[4]}{m[3]}" for m in manifest)).encode()).hexdigest()[:12]
    sizes = collections.Counter(collections.Counter(gids).values())
    info = {"dataset_version": version, "seed": seed, "ratios": ratios, "classes": names,
            "input_images": len(items), "duplicate_groups": len(groups),
            "group_size_histogram": dict(sorted(sizes.items())),
            "images_per_split": dict(collections.Counter(m[3] for m in manifest)),
            "skipped": skipped}
    (out / "dataset_info.json").write_text(json.dumps(info, indent=2))

    data_yaml = Path(data_yaml or ROOT / "configs" / "data.yaml")
    try:                                               # keep data.yaml portable between machines
        rel = out.relative_to(ROOT).as_posix()
    except ValueError:
        rel = out.as_posix()
    data_yaml.write_text(
        f"# Generated by prepare_dataset.py. 'path' is relative to ai_engine/.\n"
        f"path: {rel}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        f"names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(names)))
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", action="append", required=True, metavar="NAME=FOLDER")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    sources = [s.split("=", 1) for s in a.source]
    info = build(sources, a.out, a.seed)
    print(json.dumps({k: v for k, v in info.items() if k != "skipped"}, indent=2))
    print(f"skipped: {len(info['skipped'])}")


if __name__ == "__main__":
    main()
