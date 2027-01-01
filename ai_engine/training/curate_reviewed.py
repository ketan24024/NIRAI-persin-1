"""Make a new dataset version by applying the signed human-review decisions to a prepared dataset.

  python -m training.curate_reviewed            # run from ai_engine/: builds data/processed/v2.2 from v2
  python -m training.curate_reviewed --verify   # re-check an existing build; writes nothing

Only 'exclude' (and 'keep') decisions are supported; anything else stops the build. Excluded images are
left out, never replaced. The test split cannot be changed. Images and labels are copied byte for byte,
the source is only read, and existing output is never overwritten.
"""
import argparse
import collections
import csv
import hashlib
import json
import shutil
from pathlib import Path

from training.common import ROOT, class_names, parse_label
from training.validate_dataset import label_path, validate_image

SPLITS = ("train", "val", "test")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(p, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows(rows)


def stem(source, file):
    return f"{source}__{Path(file).stem}"


def review_files(review):
    return [Path(p) for p in (review if isinstance(review, (list, tuple)) else [review])]


def decisions(review):
    """Return {stem: row} of exclusions from one or more review files; every row must be complete."""
    out, seen = {}, set()
    for r in (row for f in review_files(review) for row in read_csv(f)):
        name = f"{r['source']}__{r['file']}"
        if stem(r["source"], r["file"]) in seen:
            raise SystemExit(f"{name}: decided more than once")
        seen.add(stem(r["source"], r["file"]))
        if r["decision"] not in ("keep", "exclude"):
            raise SystemExit(f"{name}: unsupported or missing decision '{r['decision']}'")
        if not (r["reason"] and r["reviewer"] and r["review_date"]):
            raise SystemExit(f"{name}: reason, reviewer and review_date are required")
        if r["decision"] == "exclude":
            if r["split"] not in ("train", "val"):
                raise SystemExit(f"{name}: the {r['split']} split must not change")
            out[stem(r["source"], r["file"])] = r
    return out


def files(folder):
    """{(split, stem): (image, label)}"""
    out = {}
    for s in SPLITS:
        for p in sorted((Path(folder) / "images" / s).iterdir()):
            out[(s, p.stem)] = (p, label_path(p))
    return out


def counts(folder):
    out = {}
    for s in SPLITS:
        c = collections.Counter(images=0, crop_boxes=0, weed_boxes=0, both=0, crop_only=0, weed_only=0, empty=0)
        for (split, _), (_, lab) in files(folder).items():
            if split != s:
                continue
            boxes, errs = parse_label(lab, len(class_names()))
            if errs:
                raise SystemExit(f"Invalid label {lab}: {errs}")
            crop, weed = sum(b[0] == 0 for b in boxes), sum(b[0] == 1 for b in boxes)
            c.update(images=1, crop_boxes=crop, weed_boxes=weed)
            c["both" if crop and weed else "crop_only" if crop else "weed_only" if weed else "empty"] += 1
        out[s] = dict(c)
    return out


def build(source, out, review, versions):
    source, out, versions = Path(source), Path(out), Path(versions)
    name = out.name
    targets = [out] + [versions / f"{name}_{x}" for x in ("manifest.csv", "excluded.csv", "checksums.sha256")]
    if any(t.exists() for t in targets):
        raise SystemExit(f"Version {name} already exists; nothing was changed.")
    excluded = decisions(review)
    src = files(source)
    where = {st: split for split, st in src}
    wrong = sorted(st for st, r in excluded.items() if where.get(st) != r["split"])
    if wrong:
        raise SystemExit(f"Not found in the stated split of {source}: {wrong}")
    keep = {k: v for k, v in src.items() if k[1] not in excluded}
    for split in SPLITS:
        for kind in ("images", "labels"):
            (out / kind / split).mkdir(parents=True)
    rows = []
    for (split, st), (img, lab) in keep.items():
        boxes, errs = parse_label(lab, len(class_names()))
        if errs or not boxes or validate_image(img)[1]:
            raise SystemExit(f"Invalid image or label: {img}")
        for kind, p in (("images", img), ("labels", lab)):
            shutil.copyfile(p, out / kind / split / p.name)
        rows.append([split, st, img.name, sha(img), sha(lab),
                     sum(b[0] == 0 for b in boxes), sum(b[0] == 1 for b in boxes)])
    (out / "data.yaml").write_text(
        f"# 'path' is relative to ai_engine/.\npath: data/processed/{name}\n"
        "train: images/train\nval: images/val\ntest: images/test\nnames:\n"
        + "".join(f"  {i}: {n}\n" for i, n in enumerate(class_names())), encoding="utf-8", newline="\n")
    old = json.loads((source / "dataset_info.json").read_text())
    info = {"dataset_version": hashlib.sha256("".join(sorted(r[3] + r[0] for r in rows)).encode())
            .hexdigest()[:12], "name": name, "derived_from": old["dataset_version"],
            "review_sha256": {p.name: sha(p) for p in review_files(review)},
            "excluded_images": len(excluded), "images": len(rows),
            "per_split": dict(collections.Counter(r[0] for r in rows))}
    (out / "dataset_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8", newline="\n")
    versions.mkdir(parents=True, exist_ok=True)
    write_csv(targets[1], [["split", "stem", "image", "image_sha256", "label_sha256", "crop_boxes",
                            "weed_boxes"]] + rows)
    write_csv(targets[2], [["split", "file", "image_sha256", "label_sha256", "reason", "reviewer",
                            "review_date"]]
              + [[r["split"], st + Path(r["file"]).suffix, sha(src[(r["split"], st)][0]),
                  sha(src[(r["split"], st)][1]), r["reason"], r["reviewer"], r["review_date"]]
                 for st, r in sorted(excluded.items())])
    listed = sorted(p for p in out.rglob("*") if p.is_file())
    targets[3].write_text("".join(f"{sha(p)}  {p.relative_to(out).as_posix()}\n" for p in listed),
                          encoding="utf-8", newline="\n")
    return info


def verify(source, out, review, versions, source_manifest):
    """Return ({check: bool}, details). Reads only."""
    source, out, versions = Path(source), Path(out), Path(versions)
    excluded = decisions(review)
    src, new = files(source), files(out)
    manifest = read_csv(source_manifest)
    # every publisher copy of an excluded photo, following copy-of-a-copy chains
    by_file = {(r["source"], Path(r["file"]).name): r for r in manifest}
    family = set()
    for r in manifest:
        cur, seen = r, set()
        while cur and cur["file"] not in seen:
            seen.add(cur["file"])
            if stem(cur["source"], cur["file"]) in excluded:
                family.add(r["sha256"])
                break
            cur = by_file.get((cur["source"], cur["duplicate_of"]))
    scene = {stem(r["source"], r["file"]): r["scene"] for r in manifest if r["status"] == "keep"}
    split_of_scene = collections.defaultdict(set)
    for split, st in new:
        split_of_scene[scene[st]].add(split)
    hashes = {k: sha(v[0]) for k, v in new.items()}
    on_disk = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob("*") if p.is_file()}
    listed = dict(reversed(line.split("  ", 1)) for line in
                  (versions / f"{out.name}_checksums.sha256").read_text().splitlines())
    checks = {
        "files_are_source_minus_exclusions": set(new) == {k for k in src if k[1] not in excluded},
        "no_excluded_name_in_any_split": not {st for _, st in new} & set(excluded),
        "no_excluded_photo_or_publisher_copy_bytes": not family & set(hashes.values()),
        "images_decode": all(validate_image(v[0])[1] is None for v in new.values()),
        "labels_valid_and_non_empty": all(
            v[1].exists() and (lambda p: p[0] and not p[1])(parse_label(v[1], len(class_names())))
            for v in new.values()),
        "no_orphan_labels": all({p.stem for p in (out / "labels" / s).iterdir()} ==
                                {st for split, st in new if split == s} for s in SPLITS),
        "images_and_labels_identical_to_source": all(
            sha(v[0]) == sha(src[k][0]) and sha(v[1]) == sha(src[k][1]) for k, v in new.items()),
        "test_split_identical": {k for k in new if k[0] == "test"} == {k for k in src if k[0] == "test"}
        and all(sha(new[k][i]) == sha(src[k][i]) for k in src if k[0] == "test" for i in (0, 1)),
        "no_scene_in_two_splits": all(len(s) == 1 for s in split_of_scene.values()),
        "no_identical_image_twice": len(hashes) == len(set(hashes.values())),
        "checksums_match": on_disk == listed,
    }
    scenes_x = {scene[st] for st in excluded}
    details = {"publisher_family_hashes": len(family),
               "other_photos_kept_in_same_scene": sorted([st, scene[st], split] for split, st in new
                                                         if scene[st] in scenes_x),
               "scenes": len(split_of_scene), "files_checksummed": len(listed)}
    return checks, details


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="data/processed/v2")
    ap.add_argument("--out", default="data/processed/v2.2")
    ap.add_argument("--review", nargs="+", default=["reports/v2/human_review/review_decisions.csv",
                                                    "data/versions/v2.2_additional_exclusions.csv"])
    ap.add_argument("--source-manifest", default="data/versions/v2_manifest.csv")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    src, out, versions = ROOT / a.source, ROOT / a.out, ROOT / "data" / "versions"
    review = [ROOT / p for p in a.review]
    if not a.verify:
        print(json.dumps(build(src, out, review, versions), indent=2))
    checks, details = verify(src, out, review, versions, ROOT / a.source_manifest)
    print(json.dumps({"checks": checks, "details": details, "old": counts(src), "new": counts(out)}, indent=1))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
