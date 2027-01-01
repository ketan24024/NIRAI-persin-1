"""UNIT tests: decoding, confidence filter, NMS, class mapping and schema."""
import numpy as np
import pytest

from inference.postprocessing import decode, serialize
from inference.preprocessing import LetterboxMeta
from inference.schema import validate_result

META = LetterboxMeta(scale=1.0, pad_x=0, pad_y=0, width=416, height=416)
NAMES, CONF = ["crop", "weed"], {"crop": 0.3, "weed": 0.5}


def raw(*rows):
    return np.array(rows, float).T


def test_empty_result_is_valid():
    d = decode(raw([100, 100, 50, 50, 0.01, 0.02]), META, NAMES, CONF)
    assert d == []
    validate_result(serialize("f1", None, META, d))


def test_per_class_thresholds_and_mapping():
    d = decode(raw([100, 100, 50, 50, 0.4, 0.0], [300, 300, 50, 50, 0.0, 0.4]), META, NAMES, CONF)
    assert [(x["class_id"], x["class_name"]) for x in d] == [(0, "crop")]
    assert d[0]["bbox_xyxy"] == [75.0, 75.0, 125.0, 125.0]


def test_nms_is_per_class_so_crop_and_weed_can_overlap():
    d = decode(raw([100, 100, 50, 50, .9, 0], [101, 101, 50, 50, .8, 0], [100, 100, 50, 50, 0, .7]),
               META, NAMES, CONF)
    assert sorted(x["class_name"] for x in d) == ["crop", "weed"]


def test_nan_and_off_frame_boxes_are_dropped_or_clipped():
    d = decode(raw([float("nan"), 1, 5, 5, .9, 0], [0, 0, 100, 100, .9, 0], [900, 900, 10, 10, .9, 0]),
               META, NAMES, CONF)
    assert [x["bbox_xyxy"] for x in d] == [[0.0, 0.0, 50.0, 50.0]]


def test_wrong_class_count_fails_loudly():
    with pytest.raises(ValueError):
        decode(np.zeros((7, 10)), META, NAMES, CONF)


@pytest.mark.parametrize("change", [{"coordinate_space": "ground_m"}, {"image_width": 0}, {"frame_id": ""},
                                    {"extra": 1}, {"timestamp_ms": -1}])
def test_schema_rejects_bad_results(change):
    r = serialize("f1", 0, META, [])
    r.update(change)
    with pytest.raises(ValueError):
        validate_result(r)


def test_schema_rejects_mismatched_class_name():
    det = {"class_id": 0, "class_name": "weed", "confidence": .9, "bbox_xyxy": [1, 1, 2, 2]}
    with pytest.raises(ValueError):
        validate_result(serialize("f", 0, META, [det]))
