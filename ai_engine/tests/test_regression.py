"""REGRESSION tests: comparison logic (unit) and the released model on fixed real cases."""
import json
import os

import pytest

from export.parity_check import compare
from training.common import ROOT
from training.evaluate import crop_as_weed, match
from training.regression import DIR, regressions, run_cases

CROP = (0, [0, 0, 100, 100])


def det(c, box, conf=.9):
    return {"class_id": c, "bbox_xyxy": box, "confidence": conf}


def test_crop_as_weed_counted():
    assert crop_as_weed([CROP], [det(1, [5, 5, 95, 95])]) == {0}
    assert crop_as_weed([CROP], [det(0, [5, 5, 95, 95])]) == set()
    assert crop_as_weed([CROP, (1, [20, 20, 40, 40])], [det(1, [20, 20, 40, 40])]) == set()


def test_matching_one_to_one():
    pairs, miss, extra = match([CROP], [det(0, [0, 0, 100, 100]), det(0, [1, 1, 100, 100], .5)])
    assert pairs == [(0, 0)] and miss == [] and extra == [1]


def test_regression_and_parity_rules():
    base = {"a": {"crops_found": 1, "weeds_found": 1, "crop_as_weed": 0, "false_boxes": 0}}
    worse = {"a": {"crops_found": 1, "weeds_found": 0, "crop_as_weed": 1, "false_boxes": 0}}
    assert regressions(base, base) == [] and len(regressions(worse, base)) == 2
    d = [det(0, [0, 0, 10, 10])]
    assert compare(d, d)[0] and not compare(d, [])[0] and not compare(d, [det(1, [0, 0, 10, 10])])[0]


BASE = DIR / "baseline.json"


@pytest.mark.skipif(not BASE.exists(), reason="no recorded regression baseline")
def test_model_has_not_regressed():
    """ACTUAL MODEL test. Set NIRAI_MODEL to check a new checkpoint."""
    base = json.loads(BASE.read_text())
    model = os.environ.get("NIRAI_MODEL") or ROOT / "models" / base["model"] / "best.pt"
    if not os.path.isfile(model):
        pytest.skip("trained model file not present")
    from inference.predictor import Predictor
    assert regressions(run_cases(Predictor(model)), base["results"]) == []
