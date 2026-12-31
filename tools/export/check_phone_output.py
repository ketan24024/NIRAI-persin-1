"""Compare detections saved on the phone with the release's expected output.

  python -m export.check_phone_output phone_output.json      # run from ai_engine/

phone_output.json: {"<image file name>": [{"class_id", "class_name", "confidence", "bbox_xyxy"}, ...], ...}
An image passes with the same count and classes, IoU >= 0.95 and confidence within 0.02.
An image missing from the phone file fails. Exit code 1 if any image fails.
"""
import argparse
import json
from pathlib import Path

from export.parity_check import compare
from training.common import ROOT


def check(expected, actual):
    """{image name: passed}"""
    return {name: name in actual and compare(dets, actual[name])[0] for name, dets in expected.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phone_output")
    ap.add_argument("--expected", default=ROOT / "releases" / "0.2.0" / "evidence" / "parity_expected.json")
    a = ap.parse_args()
    result = check(json.loads(Path(a.expected).read_text()), json.loads(Path(a.phone_output).read_text()))
    for name, ok in result.items():
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(result.values())}/{len(result)} images match")
    raise SystemExit(0 if all(result.values()) else 1)


if __name__ == "__main__":
    main()
