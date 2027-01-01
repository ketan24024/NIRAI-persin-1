import csv
import json

from training.curate_dataset import curate


def test_curate_drops_only_flagged_train_images(tmp_path):
    src = tmp_path / "v"
    for kind, ext in (("images", "jpg"), ("labels", "txt")):
        for split, names in (("train", ["s__a", "s__b"]), ("val", ["s__c"]), ("test", ["s__d"])):
            (src / kind / split).mkdir(parents=True)
            for n in names:
                (src / kind / split / f"{n}.{ext}").write_text(n)
    (src / "dataset_info.json").write_text(json.dumps(
        {"dataset_version": "x", "images": 4, "per_split": {"train": 2, "val": 1, "test": 1}}))
    review = tmp_path / "r.csv"
    with open(review, "w", newline="") as f:
        csv.writer(f).writerows([["split", "source", "file", "reason"], ["train", "s", "a.jpg", "why"],
                                 ["val", "s", "c.jpg", "why"]])
    info = curate(src, tmp_path / "out", review, tmp_path / "ex.csv")
    assert info["per_split"] == {"train": 1, "val": 1, "test": 1}
    assert sorted(p.stem for p in (tmp_path / "out" / "images").rglob("*.jpg")) == ["s__b", "s__c", "s__d"]
    assert not (tmp_path / "out" / "labels" / "train" / "s__a.txt").exists()
    assert (src / "images" / "train" / "s__a.jpg").exists()
