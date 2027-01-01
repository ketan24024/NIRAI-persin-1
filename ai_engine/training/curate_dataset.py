"""Make a curated copy of a prepared dataset by leaving flagged TRAIN images out.

Usage:  python -m training.curate_dataset --source data/processed/v2 --out data/processed/v2.1
No label is edited. Validation and test are copied unchanged, the source is only read, and an existing
output folder is never overwritten. The excluded files are listed in data/versions/<out>_excluded.csv.
"""
import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

from training.common import ROOT


def curate(source, out, review_csv, excluded_csv):
    source, out = Path(source), Path(out)
    if out.exists():
        raise SystemExit(f"{out} already exists; choose another --out.")
    with open(review_csv, encoding="utf-8") as f:
        flagged = {f"{r['source']}__{r['file']}": r["reason"] for r in csv.DictReader(f) if r["split"] == "train"}
    train = {p.name for p in (source / "images" / "train").iterdir()}
    missing = sorted(set(flagged) - train)
    if missing:
        raise SystemExit(f"Flagged files not found in {source}: {missing}")
    stems = {Path(n).stem for n in flagged}
    for kind in ("images", "labels"):
        for split in ("train", "val", "test"):
            (out / kind / split).mkdir(parents=True)
            for p in sorted((source / kind / split).iterdir()):
                if split == "train" and p.stem in stems:
                    continue
                shutil.copy2(p, out / kind / split / p.name)
    info = json.loads((source / "dataset_info.json").read_text())
    info["derived_from"] = info.pop("dataset_version")
    info["excluded_train_images"] = len(flagged)
    info["per_split"]["train"] -= len(flagged)
    info["images"] -= len(flagged)
    key = info["derived_from"] + "".join(sorted(flagged))
    info["dataset_version"] = hashlib.sha256(key.encode()).hexdigest()[:12]
    (out / "dataset_info.json").write_text(json.dumps(info, indent=2))
    with open(excluded_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "reason"])
        w.writerows(sorted(flagged.items()))
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="data/processed/v2")
    ap.add_argument("--out", default="data/processed/v2.1")
    ap.add_argument("--review", default="data/versions/v2_annotation_review.csv")
    a = ap.parse_args()
    out = ROOT / a.out
    print(json.dumps(curate(ROOT / a.source, out, ROOT / a.review,
                            ROOT / "data" / "versions" / f"{out.name}_excluded.csv"), indent=2))


if __name__ == "__main__":
    main()
