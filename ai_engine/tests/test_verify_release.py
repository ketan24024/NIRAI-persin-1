import json

import numpy as np

from export.verify_release import check_detections, check_hashes

LABELS, THR = ["crop", "weed"], {"crop": 0.4, "weed": 0.55}


def result(**d):
    det = {"class_id": 0, "class_name": "crop", "confidence": 0.8, "bbox_xyxy": [1, 1, 50, 50], **d}
    return {"image_width": 100, "image_height": 80, "detections": [det]}


def test_good_detection_has_no_problems():
    assert check_detections(result(), LABELS, THR) == []


def test_bad_box_class_and_confidence_are_reported():
    for bad in ({"bbox_xyxy": [1, 1, 101, 50]}, {"bbox_xyxy": [50, 1, 10, 50]}, {"class_name": "weed"},
                {"class_id": 5}, {"confidence": 0.1}):
        assert check_detections(result(**bad), LABELS, THR), bad


def test_changed_release_file_is_reported(tmp_path):
    (tmp_path / "a").write_text("x")
    (tmp_path / "manifest.json").write_text(json.dumps({"sha256": {"a": "0" * 64, "gone": "0" * 64}}))
    assert check_hashes(tmp_path) == ["a", "gone"]


def test_mapping_check_passes_for_correct_mapping_and_fails_for_shifted_boxes():
    from export.verify_release import mapping_iou
    from inference.preprocessing import letterbox
    from inference.postprocessing import unletterbox

    class Fake:
        input_size = 416
        shift = 0

        def predict(self, frame, _):
            meta = letterbox(frame, 416)[1]
            box = unletterbox([[100, 100, 200, 200]], meta)[0] + self.shift
            return {"detections": [{"class_id": 0, "bbox_xyxy": list(box)}]}

    image = np.zeros((512, 512, 3), np.uint8)
    assert mapping_iou(Fake(), image) > 0.99
    Fake.shift = 30
    assert mapping_iou(Fake(), image) < 0.99
