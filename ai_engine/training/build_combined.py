"""Build the combined, deduplicated, scene-grouped dataset (version 2) from the two sesame sources.

Two stages, run from ai_engine/:
  python -m training.build_combined plan    # slow (about 10 min): writes data/versions/v2_manifest.csv
  python -m training.build_combined build   # fast: copies the kept images into data/processed/v2

Sources are only read. Labels are copied byte for byte. An existing data/processed/v2 is never overwritten.

Rules
  exact duplicate : identical file bytes -> one kept
  near duplicate  : correlation >= NEAR_DUP after affine alignment (mirrored or not) -> one kept
  scene group     : v1 group (Kaggle) / source file name (Figshare), merged by feature matching and,
                    for Figshare, by capture times at most BURST_S seconds apart. A second, looser
                    matching pass over the kept images merges further groups. A group gets ONE split.
  split           : 70/15/15 of groups, seed 42, stratified by source and by the classes present
"""
import argparse
import collections
import csv
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

from training.common import ROOT, class_names, parse_label
from training.dedup import group_images
from training.prepare_dataset import split_groups
from training.validate_dataset import label_path, validate_image

SEED, NEAR_DUP, BURST_S = 42, 0.90, 10
CHECK = {"min_inliers": 18, "min_ratio": 0.35, "candidates": 60}   # second, looser scene pass
KAGGLE = ROOT / "data" / "raw" / "sesame_cc0"
FIGSHARE = ROOT / "data" / "working" / "figshare_sesame" / "owndataset1"
V1_MANIFEST = ROOT / "data" / "processed" / "v1" / "manifest.csv"
MANIFEST = ROOT / "data" / "versions" / "v2_manifest.csv"
OUT = ROOT / "data" / "processed" / "v2"
FIELDS = ["source", "file", "sha256", "scene", "status", "duplicate_of", "split", "crop_boxes", "weed_boxes"]


def stem_of(p):
    return p.name.split(".rf.")[0]


def capture_seconds(name):
    d = re.sub(r"\D", "", name.split("_jpg")[0].replace("_jpeg", ""))[:14]
    return int(d[6:8]) * 86400 + int(d[8:10]) * 3600 + int(d[10:12]) * 60 + min(int(d[12:14]), 59)


class Aligner:
    def __init__(self):
        cv2.setRNGSeed(0)
        cv2.setNumThreads(1)
        self.orb = cv2.ORB_create(nfeatures=600, fastThreshold=10)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        self.cache = {}

    def load(self, p):
        if p not in self.cache:
            g = cv2.resize(cv2.imread(str(p), 0), (384, 384), interpolation=cv2.INTER_AREA)
            out = []
            for im in (g, cv2.flip(g, 1)):
                kp, d = self.orb.detectAndCompute(im, None)
                out.append((cv2.GaussianBlur(im, (0, 0), 1.5).astype(np.float32), (im > 6).astype(np.uint8),
                            np.float32([k.pt for k in kp]), d))
            self.cache[p] = out
        return self.cache[p]

    def score(self, a, b):
        """Correlation of two pictures after the best affine alignment; 0 if they cannot be aligned."""
        ib, mb, pb, db = self.load(b)[0]
        best = 0.0
        for ia, ma, pa, da in self.load(a):
            if da is None or db is None:
                continue
            m = self.matcher.match(da, db)
            if len(m) < 12:
                continue
            src, dst = pa[[x.queryIdx for x in m]], pb[[x.trainIdx for x in m]]
            for fit in (cv2.estimateAffinePartial2D, cv2.estimateAffine2D):
                t, inl = fit(src, dst, ransacReprojThreshold=3.0)
                if t is None or inl.sum() < 10:
                    continue
                warped = cv2.warpAffine(ia, t, (384, 384))
                wm = cv2.warpAffine(ma, t, (384, 384), flags=cv2.INTER_NEAREST)
                v = cv2.erode(((wm > 0) & (mb > 0)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                if v.mean() < 0.35:
                    continue
                x, y = warped[v] - warped[v].mean(), ib[v] - ib[v].mean()
                den = float(np.sqrt((x * x).sum() * (y * y).sum()))
                if den:
                    best = max(best, float((x * y).sum() / den))
        return best


def quality(p):
    """Smaller is better: least blank fill, then sharpest, then name (so the choice is reproducible)."""
    g = cv2.imread(str(p), 0)
    return (round(float((g < 8).mean()), 3), -float(cv2.Laplacian(g, cv2.CV_64F).var()), p.name)


def read_items():
    items = []
    for source, paths in (("sesame_cc0", sorted(KAGGLE.glob("*.jpeg"))),
                          ("figshare_sesame", sorted(FIGSHARE.glob("*/images/*")))):
        if not paths:
            sys.exit(f"No images for {source}")
        for p in paths:
            _, err = validate_image(p)
            rows, errs = parse_label(label_path(p), len(class_names()))
            if err or errs or not label_path(p).exists():
                sys.exit(f"Invalid image or label, stopping: {p} {err} {errs}")
            items.append({"source": source, "path": p, "rows": rows,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return items


def plan(log=print):
    items = read_items()
    by_path = {it["path"]: it for it in items}
    seen = {}
    for it in items:
        first = seen.setdefault(it["sha256"], it)
        it["status"], it["duplicate_of"] = ("keep", "") if first is it else ("exact_duplicate", first["path"].name)

    with open(V1_MANIFEST, newline="", encoding="utf-8") as f:
        v1 = {r["file"]: r["group"] for r in csv.DictReader(f)}
    pre = collections.defaultdict(list)
    for it in items:
        if it["status"] == "keep":
            p = it["path"]
            pre["k" + v1[p.name] if it["source"] == "sesame_cc0" else "f" + stem_of(p)].append(p)

    parent = {k: k for k in pre}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    log(f"{len(pre)} starting groups; matching between them")
    rng = random.Random(SEED)
    reps = [(k, p) for k in sorted(pre) for p in rng.sample(sorted(pre[k]), min(3, len(pre[k])))]
    first = {}
    for (k, _), g in zip(reps, group_images([p for _, p in reps], log=log)):
        join(k, first.setdefault(g, k))
    fig = sorted((k for k in pre if k[0] == "f"), key=lambda k: capture_seconds(k[1:]))
    for a, b in zip(fig, fig[1:]):
        if capture_seconds(b[1:]) - capture_seconds(a[1:]) <= BURST_S:
            join(a, b)

    scenes = collections.defaultdict(list)
    for k, paths in pre.items():
        scenes[find(k)] += paths
    log(f"{len(scenes)} scene groups; removing near duplicates")
    aligner = Aligner()
    for n, (scene, paths) in enumerate(sorted(scenes.items())):
        kept = []
        for p in sorted(paths, key=quality):
            twin = next((q for q in kept if aligner.score(p, q) >= NEAR_DUP), None)
            if twin is None:
                kept.append(p)
            else:
                by_path[p]["status"], by_path[p]["duplicate_of"] = "near_duplicate", twin.name
            by_path[p]["scene"] = scene
        aligner.cache.clear()
        if n % 50 == 0:
            log(f"near-duplicate {n}/{len(scenes)}")
    kept = [it for it in items if it["status"] == "keep"]
    log(f"second scene pass over {len(kept)} kept images")
    first = {}
    for it, g in zip(kept, group_images([it["path"] for it in kept], log=log, **CHECK)):
        join(it["scene"], first.setdefault(g, it["scene"]))
    for it in items:
        if it["status"] != "exact_duplicate":
            it["scene"] = find(it["scene"])
    scene_of_sha = {it["sha256"]: it["scene"] for it in items if it["status"] != "exact_duplicate"}

    strata = collections.defaultdict(list)
    for it in items:
        it["scene"] = scene_of_sha[it["sha256"]]
        if it["status"] == "keep":
            strata[it["scene"]] += [r[0] for r in it["rows"]] + [10 if it["source"] == "sesame_cc0" else 11]
    split_of = split_groups(strata, seed=SEED)

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for it in items:
            p = it["path"]
            rel = p.name if it["source"] == "sesame_cc0" else p.relative_to(FIGSHARE).as_posix()
            w.writerow([it["source"], rel, it["sha256"], it["scene"], it["status"], it["duplicate_of"],
                        split_of[it["scene"]] if it["status"] == "keep" else "",
                        sum(r[0] == 0 for r in it["rows"]), sum(r[0] == 1 for r in it["rows"])])
    log(f"wrote {MANIFEST}")


def build(manifest=MANIFEST, out=OUT, roots=None):
    roots = roots or {"sesame_cc0": KAGGLE, "figshare_sesame": FIGSHARE}
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty. Nothing was changed.")
    with open(manifest, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["status"] == "keep"]
    for r in rows:                                     # check every source before writing anything
        r["path"] = roots[r["source"]] / r["file"]
        if hashlib.sha256(r["path"].read_bytes()).hexdigest() != r["sha256"]:
            sys.exit(f"Source file differs from the manifest: {r['path']}")
    for r in rows:
        stem = f"{r['source']}__{r['path'].stem}"
        for sub, src, ext in (("images", r["path"], r["path"].suffix.lower()),
                              ("labels", label_path(r["path"]), ".txt")):
            dst = out / sub / r["split"] / (stem + ext)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    (out / "data.yaml").write_text(
        "# 'path' is relative to ai_engine/.\npath: data/processed/v2\n"
        "train: images/train\nval: images/val\ntest: images/test\nnames:\n"
        + "".join(f"  {i}: {n}\n" for i, n in enumerate(class_names())), encoding="utf-8")
    info = {"dataset_version": hashlib.sha256("".join(sorted(r["sha256"] + r["split"] for r in rows)).encode())
            .hexdigest()[:12], "seed": SEED, "near_duplicate_threshold": NEAR_DUP, "burst_seconds": BURST_S,
            "images": len(rows), "per_split": dict(collections.Counter(r["split"] for r in rows))}
    (out / "dataset_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["plan", "build"])
    if ap.parse_args().stage == "plan":
        plan()
    else:
        print(json.dumps(build(), indent=2))


if __name__ == "__main__":
    main()
