import json

from export.check_phone_output import check

DET = {"class_id": 1, "class_name": "weed", "confidence": 0.8, "bbox_xyxy": [10, 10, 50, 50]}


def test_identical_output_passes():
    assert check({"a.jpg": [DET]}, {"a.jpg": [DET]}) == {"a.jpg": True}


def test_shifted_box_fails():
    moved = {**DET, "bbox_xyxy": [30, 30, 70, 70]}
    assert check({"a.jpg": [DET]}, {"a.jpg": [moved]}) == {"a.jpg": False}


def test_missing_image_fails_even_when_nothing_was_expected():
    assert check({"a.jpg": []}, {}) == {"a.jpg": False}
