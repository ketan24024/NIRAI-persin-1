"""Rebuild the fixed regression images and cases.yaml from the prepared TEST split (dataset 96e681e7c732).

Usage: python tests/regression/build_cases.py
'kind: real' is an unchanged test image. 'kind: synthetic' is composed or altered from real test images
to cover a situation the test split does not contain. Synthetic cases are not field evidence.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from training.evaluate import load_split  # noqa: E402

DIR = ROOT / "tests" / "regression"


def main():
    samples = {p.stem.split("__")[1]: (im, t) for p, im, t in load_split(ROOT / "configs" / "data.yaml", "test")}
    cases = []

    def add(cid, category, kind, im, truth, note):
        (DIR / "images").mkdir(exist_ok=True)
        cv2.imwrite(str(DIR / "images" / f"{cid}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
        cases.append({"id": cid, "image": f"{cid}.jpg", "category": category, "kind": kind, "note": note,
                      "truth": [[c, *[round(float(v), 1) for v in b]] for c, b in truth]})

    def real(cid, name, category, note):
        im, t = samples[name]
        add(cid, category, "real", im, t, note)

    crop_im, crop_t = samples["agri_0_1959"]
    weed_im, weed_t = samples["agri_0_1612"]
    both = np.hstack([crop_im, weed_im])
    w = crop_im.shape[1]
    add("crop_near_weed", "crop near weed", "synthetic", both,
        crop_t + [(c, [b[0] + w, b[1], b[2] + w, b[3]]) for c, b in weed_t], "two test images side by side")
    real("overlap_a", "agri_0_3569", "overlapping plants", "two overlapping crops")
    real("overlap_b", "agri_0_5147", "overlapping plants", "two overlapping crops")
    real("small_a", "agri_0_2792", "small plants", "many small seedlings; labels are known to be incomplete")
    real("small_b", "agri_0_4355", "small plants", "many small seedlings; labels are known to be incomplete")
    canvas = cv2.resize(samples["agri_0_1146"][0], None, fx=0.25, fy=0.25)
    bg = samples["agri_0_1612"][0]
    soil = cv2.resize(bg[int(bg.shape[0] * .35):int(bg.shape[0] * .95), int(bg.shape[1] * .55):], (512, 512))
    base = soil.copy()
    base[200:328, 200:328] = canvas
    add("small_weed", "small weeds", "synthetic", base,
        [(c, [200 + v * 0.25 for v in b]) for c, b in samples["agri_0_1146"][1]],
        "weed shrunk to quarter size on an enlarged soil patch")
    for name, label in [("agri_0_1627", "weed"), ("agri_0_1959", "crop")]:
        im, t = samples[name]
        add(f"low_light_{label}", "low lighting", "synthetic", cv2.convertScaleAbs(im, alpha=0.35), t,
            "brightness scaled to 35 percent")
    im = samples["agri_0_1612"][0]
    h, wd = im.shape[:2]
    add("soil_debris", "soil and debris", "synthetic",
        cv2.resize(im[int(h * .35):int(h * .95), int(wd * .55):], (512, 512)), [],
        "plant-free crop of a test image; any detection is a false box")
    real("ambiguous_dry", "agri_0_1885", "ambiguous", "dry, straggly weed with no clear outline")
    real("ambiguous_label", "agri_0_1168", "ambiguous", "labelled crop but leaves differ from typical sesame")
    (DIR / "cases.yaml").write_text(yaml.safe_dump({"dataset_version": "96e681e7c732", "cases": cases},
                                                   sort_keys=False, default_flow_style=None))
    print(f"{len(cases)} cases written")


if __name__ == "__main__":
    main()
