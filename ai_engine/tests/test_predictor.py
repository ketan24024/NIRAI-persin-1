"""MOCK tests (no trained network) plus model-loading failure tests."""
import numpy as np
import pytest

from inference import predictor as P
from inference.preprocessing import InvalidFrameError
from inference.schema import validate_result
from inference.visualizer import draw

CFG = {"input_size": 416, "confidence": {"crop": .25, "weed": .25}, "nms_iou": .45,
       "max_detections": 10, "min_side": 64, "max_side": 8192}


@pytest.fixture
def mock_model(tmp_path, monkeypatch):
    loads = []

    def backend(path, size):
        loads.append(path)
        return (lambda x: np.array([[208, 208, 104, 104, 0.1, 0.9]], float).T), ["crop", "weed"], size
    monkeypatch.setitem(P.BACKENDS, ".mock", backend)
    f = tmp_path / "m.mock"
    f.write_bytes(b"MOCK")
    return f, loads


def test_loads_once_and_returns_original_coordinates(mock_model):
    path, loads = mock_model
    p = P.Predictor(path, CFG)
    im = np.zeros((720, 1280, 3), np.uint8)
    for i in range(3):
        r = validate_result(p.predict(im, f"f{i}", 5))
    assert len(loads) == 1
    assert (r["image_width"], r["image_height"]) == (1280, 720)
    assert r["detections"][0]["bbox_xyxy"] == [480.0, 200.0, 800.0, 520.0]


def test_invalid_frame_raises_instead_of_returning_empty(mock_model):
    p = P.Predictor(mock_model[0], CFG)
    with pytest.raises(InvalidFrameError):
        p.predict(None, "f")
    with pytest.raises(InvalidFrameError):
        p.predict(np.zeros((100, 100, 3), np.uint8), "")


def test_visualizer_does_not_modify_input_or_result(mock_model):
    p = P.Predictor(mock_model[0], CFG)
    im = np.zeros((416, 416, 3), np.uint8)
    r = p.predict(im, "f")
    before = str(r)
    assert draw(im, r).any() and not im.any() and str(r) == before


@pytest.mark.parametrize("name,content", [("missing.pt", None), ("junk.pt", b"junk"), ("junk.onnx", b"junk"),
                                          ("model.h5", b"x")])
def test_model_load_failures(tmp_path, name, content):
    f = tmp_path / name
    if content:
        f.write_bytes(content)
    with pytest.raises(P.ModelLoadError):
        P.Predictor(f, CFG)


def test_bad_threshold_config(mock_model):
    with pytest.raises(P.ModelLoadError):
        P.Predictor(mock_model[0], {**CFG, "confidence": {"crop": .2}})


def test_class_order_mismatch(mock_model, monkeypatch):
    monkeypatch.setitem(P.BACKENDS, ".mock", lambda p, s: (None, ["weed", "crop"], s))
    with pytest.raises(P.ModelLoadError):
        P.Predictor(mock_model[0], CFG)


@pytest.mark.parametrize("ts", [-1, 1.5, "123", True])
def test_bad_timestamp_is_rejected(mock_model, ts):
    predictor = P.Predictor(mock_model[0], config=CFG)
    with pytest.raises(InvalidFrameError):
        predictor.predict(np.zeros((480, 640, 3), np.uint8), "f1", timestamp_ms=ts)


@pytest.mark.parametrize("ts", [None, 0, 1700000000000])
def test_good_timestamp_passes_schema(mock_model, ts):
    result = P.Predictor(mock_model[0], config=CFG).predict(np.zeros((480, 640, 3), np.uint8), "f1", timestamp_ms=ts)
    assert validate_result(result)["timestamp_ms"] == ts
