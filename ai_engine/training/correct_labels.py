"""Make a new dataset version by changing the class of reviewed boxes. Coordinates are never changed.

  python -m training.correct_labels            # run from ai_engine/: builds data/processed/v2.3 from v2.2
  python -m training.correct_labels --verify   # re-check an existing build; writes nothing

Each correction names the box, its old class and its exact coordinate text; any mismatch stops the build
before anything is written. Only the class digit changes. The test split cannot be changed, the source is
only read, and existing output is never overwritten.
"""
import argparse
import collections
import hashlib
import json
import shutil
from pathlib import Path

from training.common import ROOT, class_names, parse_label
from training.curate_reviewed import SPLITS, counts, files, read_csv, sha, write_csv
from training.validate_dataset import validate_image


def plan(source, corrections):
    """Return {(split, stem): corrected label bytes}. Writes nothing."""
    src, out = files(source), {}
    rows = read_csv(corrections)
    if not rows:
        raise SystemExit("No corrections listed")
    for r in rows:
        key = (r["split"], Path(r["file"]).stem)
        if r["split"] not in ("train", "val") or key not in src:
            raise SystemExit(f"{r['file']}: not a train or val image of {source}")
        if not (r["reason"] and r["certainty"] and r["reviewer"] and r["review_date"]):
            raise SystemExit(f"{r['file']}: reason, certainty, reviewer and review_date are required")
        lines = out.get(key, src[key][1].read_bytes()).splitlines(keepends=True)
        n = int(r["box_number"]) - 1
        body = lines[n].rstrip(b"\r\n") if 0 <= n < len(lines) else b""
        want = " ".join([r["old_class"], r["x"], r["y"], r["w"], r["h"]]).encode()
        new = r["new_class"]
        if body != want or new == r["old_class"] or new not in map(str, range(len(class_names()))):
            raise SystemExit(f"{r['file']} box {r['box_number']}: found {body!r}, expected {want!r}")
        lines[n] = new.encode() + lines[n][len(r["old_class"]):]
        out[key] = b"".join(lines)
    return out


def build(source, out, corrections, versions):
    source, out, versions = Path(source), Path(out), Path(versions)
    name = out.name
    manifest, checksums = (versions / f"{name}_{x}" for x in ("manifest.csv", "checksums.sha256"))
    if any(t.exists() for t in (out, manifest, checksums)):
        raise SystemExit(f"Version {name} already exists; nothing was changed.")
    changed = plan(source, corrections)
    for split in SPLITS:
        for kind in ("images", "labels"):
            (out / kind / split).mkdir(parents=True)
    rows = []
    for (split, st), (img, lab) in files(source).items():
        shutil.copyfile(img, out / "images" / split / img.name)
        target = out / "labels" / split / lab.name
        if (split, st) in changed:
            target.write_bytes(changed[(split, st)])
        else:
            shutil.copyfile(lab, target)
        boxes, errs = parse_label(target, len(class_names()))
        if errs or not boxes or validate_image(img)[1]:
            raise SystemExit(f"Invalid image or label: {img}")
        rows.append([split, st, img.name, sha(img), sha(target),
                     sum(b[0] == 0 for b in boxes), sum(b[0] == 1 for b in boxes)])
    text = (source / "data.yaml").read_text(encoding="utf-8")
    (out / "data.yaml").write_text(text.replace(f"data/processed/{source.name}", f"data/processed/{name}"),
                                   encoding="utf-8", newline="\n")
    old = json.loads((source / "dataset_info.json").read_text())
    # label hashes are part of the id, so a class change gives a new id
    key = "".join(sorted(r[3] + r[4] + r[0] for r in rows))
    info = {"dataset_version": hashlib.sha256(key.encode()).hexdigest()[:12], "name": name,
            "derived_from": old["dataset_version"], "corrections_sha256": sha(corrections),
            "changed_labels": len(changed), "images": len(rows),
            "per_split": dict(collections.Counter(r[0] for r in rows))}
    (out / "dataset_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8", newline="\n")
    versions.mkdir(parents=True, exist_ok=True)
    write_csv(manifest, [["split", "stem", "image", "image_sha256", "label_sha256", "crop_boxes",
                          "weed_boxes"]] + rows)
    listed = sorted(p for p in out.rglob("*") if p.is_file())
    checksums.write_text("".join(f"{sha(p)}  {p.relative_to(out).as_posix()}\n" for p in listed),
                         encoding="utf-8", newline="\n")
    return info


def verify(source, out, corrections, versions):
    """Return {check: bool}. Reads only."""
    source, out, versions = Path(source), Path(out), Path(versions)
    src, new, changed = files(source), files(out), plan(source, corrections)
    on_disk = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob("*") if p.is_file()}
    listed = dict(reversed(line.split("  ", 1)) for line in
                  (versions / f"{out.name}_checksums.sha256").read_text().splitlines())
    manifest = {(r["split"], r["stem"]): r for r in read_csv(versions / f"{out.name}_manifest.csv")}
    same = set(src) == set(new)
    return {
        "same_images_and_splits_as_source": same,
        "images_identical_to_source": same and all(sha(new[k][0]) == sha(src[k][0]) for k in src),
        "only_listed_labels_changed": same and {k for k in src if src[k][1].read_bytes()
                                                != new[k][1].read_bytes()} == set(changed),
        "changed_labels_exactly_as_planned": all(new[k][1].read_bytes() == v for k, v in changed.items()),
        "test_split_identical": same and all(sha(new[k][i]) == sha(src[k][i])
                                             for k in src if k[0] == "test" for i in (0, 1)),
        "images_decode": all(validate_image(v[0])[1] is None for v in new.values()),
        "labels_valid_and_non_empty": all((lambda p: p[0] and not p[1])(parse_label(v[1], len(class_names())))
                                          for v in new.values()),
        "no_orphan_labels": all({p.stem for p in (out / "labels" / s).iterdir()} ==
                                {st for split, st in new if split == s} for s in SPLITS),
        "manifest_matches_files": set(manifest) == set(new) and all(
            manifest[k]["image_sha256"] == sha(v[0]) and manifest[k]["label_sha256"] == sha(v[1])
            for k, v in new.items()),
        "checksums_match": on_disk == listed,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="data/processed/v2.2")
    ap.add_argument("--out", default="data/processed/v2.3")
    ap.add_argument("--corrections", default="data/versions/v2.3_label_corrections.csv")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    src, out, cor, versions = ROOT / a.source, ROOT / a.out, ROOT / a.corrections, ROOT / "data" / "versions"
    if not a.verify:
        print(json.dumps(build(src, out, cor, versions), indent=2))
    checks = verify(src, out, cor, versions)
    print(json.dumps({"checks": checks, "old": counts(src), "new": counts(out)}))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
