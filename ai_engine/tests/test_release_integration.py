"""Error handling and output contract with the real release models. Skips what is not present."""
import numpy as np
import pytest

from inference.predictor import ModelLoadError, Predictor
from inference.preprocessing import InvalidFrameError
from inference.schema import validate_result
from training.common import ROOT

RELEASE = ROOT / "releases" / "0.2.0"
MODELS = ["weights/best.pt", "mobile/nirai.onnx", "mobile/nirai.tflite"]


@pytest.fixture(scope="module", params=MODELS)
def predictor(request):
    path = RELEASE / request.param
    if not path.is_file():
        pytest.skip("release not present")
    if path.suffix == ".tflite":
        pytest.importorskip("ai_edge_litert")
    return Predictor(path, config=RELEASE / "config" / "inference.yaml")


def test_blank_frame_gives_a_valid_empty_result(predictor):
    result = validate_result(predictor.predict(np.zeros((480, 640, 3), np.uint8), "blank"))
    assert result["detections"] == [] and result["image_width"] == 640


@pytest.mark.parametrize("frame", [None, np.zeros((480, 640), np.uint8), np.zeros((480, 640, 4), np.uint8),
                                   np.zeros((480, 640, 3), np.float32), np.zeros((32, 32, 3), np.uint8)])
def test_unusable_frames_raise_instead_of_returning_nothing(predictor, frame):
    with pytest.raises(InvalidFrameError):
        predictor.predict(frame, "bad")


@pytest.mark.parametrize("name", ["broken.pt", "broken.onnx", "broken.tflite"])
def test_corrupt_model_file_raises(tmp_path, name):
    (tmp_path / name).write_bytes(b"not a model")
    with pytest.raises(ModelLoadError):
        Predictor(tmp_path / name)
